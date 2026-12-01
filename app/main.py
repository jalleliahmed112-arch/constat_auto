"""Application FastAPI principale : API Constat, Assistant, Historique et Frontend."""

from datetime import datetime, timezone
from pathlib import Path
import time
from typing import Annotated
import uuid

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.agent import executer_agent
from app.config import (
    MODE_INFERENCE,
    MODELE_TEXTE,
    MODELE_VISION,
    SEUIL_CONFIANCE,
    TAILLE_MAX_IMAGE_OCTETS,
)
from app.historique import charger_historique, enregistrer_constat
from app.providers import CONSIGNE_VISION_B, get_vision_provider
from app.regles_metier import appliquer_regles_constat, valider_image_binaire
from app.schemas import (
    AgentRequest,
    AgentResponse,
    ConstatPhotoResult,
    ConstatResponse,
    DegatDetecte,
    PredictionModele,
)

DOSSIER_STATIC = Path(__file__).resolve().parent / "static"

app = FastAPI(
    title="Constat Auto — Aide au constat de dégâts",
    description=(
        "API de constat de dégâts automobiles avec règles métier déterministes, "
        "gestion d'incertitude, agent outillé et RAG."
    ),
    version="1.0.0",
)

if DOSSIER_STATIC.exists():
    app.mount("/static", StaticFiles(directory=str(DOSSIER_STATIC)), name="static")


def _agreger_predictions(predictions: list[PredictionModele]) -> PredictionModele:
    """Agrège plusieurs photos d'un même sinistre en une prédiction consolidée."""
    if len(predictions) == 1:
        return predictions[0]

    # Si au moins une photo n'est pas une voiture -> refus explicite du dossier
    for pred in predictions:
        if not pred.est_voiture:
            return PredictionModele(
                est_voiture=False,
                raison_refus=pred.raison_refus or "Une des photos envoyées ne montre pas une voiture.",
                degats=[],
                cout_estime=0.0,
                confiance=pred.confiance,
                resume_modele=pred.resume_modele,
            )

    tous_degats: list[DegatDetecte] = []
    cout_total = 0.0
    confiance_min = 1.0
    resumes: list[str] = []

    for pred in predictions:
        tous_degats.extend(pred.degats)
        cout_total += pred.cout_estime
        confiance_min = min(confiance_min, pred.confiance)
        if pred.resume_modele:
            resumes.append(pred.resume_modele)

    return PredictionModele(
        est_voiture=True,
        degats=tous_degats,
        cout_estime=round(cout_total, 2),
        confiance=round(confiance_min, 4),
        resume_modele=" | ".join(resumes),
    )


@app.get("/", include_in_schema=False)
def accueil():
    """Sert la page web principale (Constat, Assistant, Historique)."""
    index = DOSSIER_STATIC / "index.html"
    if not index.exists():
        return {"message": "API Constat Auto active. Interface HTML non trouvée."}
    return FileResponse(index)


@app.get("/health")
def health():
    """État de santé du service et mode d'inférence actif."""
    return {
        "status": "ok",
        "mode": MODE_INFERENCE,
        "model_vision": MODELE_VISION if MODE_INFERENCE == "reel" else "mock-vision-v1",
        "model_texte": MODELE_TEXTE if MODE_INFERENCE == "reel" else "mock-agent-v1",
        "seuil_confiance": SEUIL_CONFIANCE,
    }


@app.post("/constat", response_model=ConstatResponse)
def creer_constat(
    images: Annotated[list[UploadFile] | None, File()] = None,
    image: Annotated[UploadFile | None, File()] = None,
):
    """
    Analyse une ou plusieurs photos de véhicule et renvoie un constat structuré.

    Accepte soit le champ `image` (photo unique), soit le champ `images` (multi-photos).
    """
    fichiers: list[UploadFile] = []
    if image is not None:
        fichiers.append(image)
    if images:
        fichiers.extend(images)

    if not fichiers:
        raise HTTPException(
            status_code=422,
            detail="Aucune image fournie. Envoyez un champ 'image' ou 'images'.",
        )

    debut = time.perf_counter()

    # 1. Validation binaire réelle (413 / 415) AVANT tout appel au modèle
    contenus_valides: list[tuple[str, bytes, str]] = []
    for fichier in fichiers:
        contenu = fichier.file.read()
        mime_type = valider_image_binaire(contenu, TAILLE_MAX_IMAGE_OCTETS)
        contenus_valides.append((fichier.filename or "photo.jpg", contenu, mime_type))

    # 2. Appel au fournisseur configuré (simulé ou réel)
    try:
        provider = get_vision_provider(MODE_INFERENCE)
        predictions: list[PredictionModele] = []
        details_photos: list[ConstatPhotoResult] = []
        for nom_fichier, contenu, mime_type in contenus_valides:
            pred = provider.analyser_image(
                contenu=contenu,
                mime_type=mime_type,
                nom_fichier=nom_fichier,
                consigne=CONSIGNE_VISION_B,
            )
            predictions.append(pred)
            details_photos.append(
                ConstatPhotoResult(
                    nom_fichier=nom_fichier,
                    mime_type=mime_type,
                    taille_octets=len(contenu),
                    est_voiture=pred.est_voiture,
                    degats=pred.degats,
                    cout_estime=pred.cout_estime,
                    confiance=pred.confiance,
                    resume_modele=pred.resume_modele,
                )
            )
    except HTTPException:
        raise
    except Exception as exc:
        # Jamais d'exception brute ou de clé API renvoyée au client (Atelier 1)
        raise HTTPException(
            status_code=503,
            detail="Service d'analyse d'image temporairement indisponible.",
        ) from exc

    # 3. Consolidation + Règles métier déterministes (gravité + décision)
    pred_globale = _agreger_predictions(predictions)
    statut, raison_statut, gravite, requires_review = appliquer_regles_constat(
        pred_globale,
        seuil_confiance=SEUIL_CONFIANCE,
    )

    constat = ConstatResponse(
        id=f"CST-{uuid.uuid4().hex[:8].upper()}",
        date_creation=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        provider=provider.name,
        model=provider.model,
        latency_ms=round((time.perf_counter() - debut) * 1000, 1),
        est_voiture=pred_globale.est_voiture,
        statut=statut,
        raison_statut=raison_statut,
        requires_review=requires_review,
        gravite=gravite,
        degats=pred_globale.degats,
        cout_estime=pred_globale.cout_estime,
        confiance=pred_globale.confiance,
        details_photos=details_photos,
    )
    enregistrer_constat(constat)
    return constat


@app.post("/assistant", response_model=AgentResponse)
def poser_question_assistant(payload: AgentRequest):
    """Interroge l'agent outillé (3 outils JSON Schema, max_tours=5, citations RAG)."""
    try:
        res = executer_agent(payload.question, mode=MODE_INFERENCE, max_tours=5)
        return AgentResponse(**res)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Service d'assistant temporairement indisponible.",
        ) from exc


@app.get("/historique")
def lire_historique():
    """Retourne l'historique des constats enregistrés dans data/historique.json."""
    return {"total": len(charger_historique()), "items": charger_historique()}
