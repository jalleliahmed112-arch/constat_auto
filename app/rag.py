"""Module RAG (Retrieval Augmented Generation) inspiré de l'Atelier 4.

Découpe les fichiers Markdown de docs/ aux titres '## ', calcule des vecteurs
normalisés (fastembed si installé, sinon TF-IDF n-grammes local en NumPy),
et retrouve les k passages les plus proches par produit scalaire cosinus.
"""

from dataclasses import dataclass
import math
from pathlib import Path
import re
import unicodedata

import numpy as np

from app.config import DOSSIER_DOCS


@dataclass
class PassageDoc:
    """Un passage issu du découpage d'un document Markdown."""

    id: str
    source: str
    titre: str
    texte: str


def _normaliser_texte(texte: str) -> str:
    """Minuscules, suppression des accents et ponctuation simple pour le repli lexical."""
    texte = texte.lower()
    texte = "".join(
        c for c in unicodedata.normalize("NFD", texte) if unicodedata.category(c) != "Mn"
    )
    texte = re.sub(r"[^a-z0-9_]+", " ", texte)
    return " ".join(texte.split())


def decouper_markdown_en_passages(dossier_docs: Path = DOSSIER_DOCS) -> list[PassageDoc]:
    """Découpe tous les fichiers .md de docs/ aux titres '##' en gardant la source."""
    passages: list[PassageDoc] = []
    compteur = 1

    for chemin in sorted(dossier_docs.glob("*.md")):
        lignes = chemin.read_text(encoding="utf-8").splitlines()
        titre_courant = chemin.stem
        bloc_lignes: list[str] = []

        def vider_bloc() -> None:
            nonlocal compteur
            contenu = "\n".join(bloc_lignes).strip()
            if contenu:
                passages.append(
                    PassageDoc(
                        id=f"P{compteur:02d}",
                        source=f"docs/{chemin.name}",
                        titre=titre_courant,
                        texte=contenu,
                    )
                )
                compteur += 1

        for ligne in lignes:
            if ligne.startswith("## "):
                vider_bloc()
                titre_courant = ligne[3:].strip()
                bloc_lignes = [titre_courant]
            elif not ligne.startswith("# "):
                bloc_lignes.append(ligne)
        vider_bloc()

    return passages


def _extraire_termes(texte: str) -> list[str]:
    """Extrait mots + trigrammes de caractères pour tolérer les fautes et flexions."""
    norm = _normaliser_texte(texte)
    mots = norm.split()
    termes = list(mots)
    for mot in mots:
        if len(mot) >= 4:
            for i in range(len(mot) - 2):
                termes.append(f"#{mot[i:i+3]}")
    return termes


class IndexRAG:
    """Index vectoriel local des passages de docs/ (cosinus = index @ vecteur)."""

    def __init__(self, passages: list[PassageDoc]):
        self.passages = passages
        self.vocabulaire: dict[str, int] = {}
        self.idf: np.ndarray = np.array([], dtype=np.float32)
        self.matrice: np.ndarray = np.zeros((0, 0), dtype=np.float32)
        self._construire_index()

    def _construire_index(self) -> None:
        if not self.passages:
            return
        docs_termes = [_extraire_termes(f"{p.titre} {p.texte}") for p in self.passages]
        df: dict[str, int] = {}
        for termes in docs_termes:
            for t in set(termes):
                df[t] = df.get(t, 0) + 1

        self.vocabulaire = {t: idx for idx, t in enumerate(sorted(df.keys()))}
        n_docs = len(docs_termes)
        self.idf = np.zeros(len(self.vocabulaire), dtype=np.float32)
        for terme, idx in self.vocabulaire.items():
            self.idf[idx] = math.log((1.0 + n_docs) / (1.0 + df[terme])) + 1.0

        matrice = np.zeros((n_docs, len(self.vocabulaire)), dtype=np.float32)
        for ligne_idx, termes in enumerate(docs_termes):
            vec = self._vectoriser_termes(termes)
            matrice[ligne_idx] = vec
        self.matrice = matrice

    def _vectoriser_termes(self, termes: list[str]) -> np.ndarray:
        vec = np.zeros(len(self.vocabulaire), dtype=np.float32)
        if not termes or not self.vocabulaire:
            return vec
        comptes: dict[int, int] = {}
        for t in termes:
            idx = self.vocabulaire.get(t)
            if idx is not None:
                comptes[idx] = comptes.get(idx, 0) + 1
        for idx, nb in comptes.items():
            vec[idx] = (1.0 + math.log(nb)) * self.idf[idx]
        norme = float(np.linalg.norm(vec))
        if norme > 0:
            vec /= norme
        return vec

    def encoder(self, requete: str) -> np.ndarray:
        """Encode une question dans le même espace vectoriel normalisé."""
        return self._vectoriser_termes(_extraire_termes(requete))

    def chercher(self, question: str, k: int = 3) -> list[tuple[PassageDoc, float]]:
        """Retourne les k passages les plus proches triés par cosinus décroissant."""
        if not self.passages or self.matrice.size == 0:
            return []
        vecteur_q = self.encoder(question)
        scores = self.matrice @ vecteur_q
        k_eff = min(k, len(self.passages))
        positions = np.argsort(scores)[::-1][:k_eff]
        return [(self.passages[int(pos)], float(scores[int(pos)])) for pos in positions]


_INDEX_CACHE: IndexRAG | None = None


def obtenir_index_rag(forcer_rechargement: bool = False) -> IndexRAG:
    """Retourne l'index RAG mis en cache pour éviter de relire docs/ à chaque appel."""
    global _INDEX_CACHE
    if _INDEX_CACHE is None or forcer_rechargement:
        passages = decouper_markdown_en_passages(DOSSIER_DOCS)
        _INDEX_CACHE = IndexRAG(passages)
    return _INDEX_CACHE


def chercher_passages(question: str, k: int = 3) -> list[dict]:
    """Interface simple utilisée par l'agent et l'évaluation Recall@k."""
    index = obtenir_index_rag()
    resultats = index.chercher(question, k=k)
    return [
        {
            "id": p.id,
            "source": p.source,
            "titre": p.titre,
            "score": round(score, 4),
            "texte": p.texte,
        }
        for p, score in resultats
    ]
