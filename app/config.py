"""Configuration centralisée chargée depuis le fichier .env."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Chargement des variables d'environnement depuis .env (sans jamais le committer)
RACINE_PROJET = Path(__file__).resolve().parent.parent
load_dotenv(RACINE_PROJET / ".env")


def normaliser_mode(valeur: str) -> str:
    """Convertit les alias éventuels vers 'simule' ou 'reel'."""
    v = (valeur or "simule").strip().lower()
    if v in {"reel", "real", "production"}:
        return "reel"
    return "simule"


MODE_INFERENCE: str = normaliser_mode(os.getenv("MODE_INFERENCE", "simule"))
GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "").strip()
MODELE_VISION: str = os.getenv("MODELE_VISION", "qwen/qwen3.8-27b").strip()
MODELE_TEXTE: str = os.getenv("MODELE_TEXTE", "qwen/qwen3.8-27b").strip()
SEUIL_CONFIANCE: float = float(os.getenv("SEUIL_CONFIANCE", "0.70"))
TAILLE_MAX_IMAGE_OCTETS: int = int(os.getenv("TAILLE_MAX_IMAGE_OCTETS", str(5 * 1024 * 1024)))

DOSSIER_DOCS: Path = RACINE_PROJET / "docs"
DOSSIER_DATA: Path = RACINE_PROJET / "data"
DOSSIER_RESULTATS: Path = RACINE_PROJET / "resultats"
FICHIER_HISTORIQUE: Path = DOSSIER_DATA / "historique.json"
