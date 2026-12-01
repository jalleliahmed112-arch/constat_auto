"""Gestion de l'historique des constats dans un fichier JSON local."""

import json
import threading
from pathlib import Path

from app.config import FICHIER_HISTORIQUE
from app.schemas import ConstatResponse

_VERROU = threading.Lock()


def charger_historique(chemin: Path = FICHIER_HISTORIQUE) -> list[dict]:
    """Lit la liste des constats enregistrés depuis le fichier JSON."""
    with _VERROU:
        if not chemin.exists():
            return []
        try:
            contenu = json.loads(chemin.read_text(encoding="utf-8"))
            return contenu if isinstance(contenu, list) else []
        except (json.JSONDecodeError, OSError):
            return []


def enregistrer_constat(
    constat: ConstatResponse,
    chemin: Path = FICHIER_HISTORIQUE,
) -> None:
    """Ajoute un constat en tête de l'historique JSON."""
    with _VERROU:
        chemin.parent.mkdir(parents=True, exist_ok=True)
        existants: list[dict] = []
        if chemin.exists():
            try:
                donnees = json.loads(chemin.read_text(encoding="utf-8"))
                if isinstance(donnees, list):
                    existants = donnees
            except (json.JSONDecodeError, OSError):
                existants = []

        existants.insert(0, constat.model_dump())
        chemin.write_text(
            json.dumps(existants, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


def obtenir_constat_par_id(
    constat_id: str,
    chemin: Path = FICHIER_HISTORIQUE,
) -> dict | None:
    """Recherche un constat précis par son identifiant."""
    for entree in charger_historique(chemin):
        if entree.get("id") == constat_id:
            return entree
    return None
