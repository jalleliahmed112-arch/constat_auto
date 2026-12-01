"""Règles métier déterministes et validation binaire des images."""

from fastapi import HTTPException

from app.schemas import (
    DegatDetecte,
    NiveauGravite,
    PredictionModele,
    StatutDecision,
)

# Signatures d'octets magiques réelles (indépendantes de l'extension du fichier)
SIGNATURE_JPEG = b"\xff\xd8\xff"
SIGNATURE_PNG = b"\x89PNG\r\n\x1a\n"

SEUIL_COUT_EXPERT_TND = 1000.0


def detecter_type_image(contenu: bytes) -> str | None:
    """Identifie le format réel d'une image par ses premiers octets."""
    if contenu.startswith(SIGNATURE_JPEG):
        return "image/jpeg"
    if contenu.startswith(SIGNATURE_PNG):
        return "image/png"
    return None


def valider_image_binaire(contenu: bytes, taille_max_octets: int) -> str:
    """
    Valide la taille et le type réel d'une image.

    - Retourne 'image/jpeg' ou 'image/png' si valide.
    - Lève HTTP 413 si le fichier dépasse taille_max_octets.
    - Lève HTTP 415 si les octets magiques ne correspondent ni à JPEG ni à PNG.
    - Lève HTTP 422 si le fichier est vide.
    """
    if not contenu:
        raise HTTPException(
            status_code=422,
            detail="Le fichier envoyé est vide.",
        )
    if len(contenu) > taille_max_octets:
        raise HTTPException(
            status_code=413,
            detail=(
                f"Image trop volumineuse ({len(contenu)} octets). "
                f"Limite autorisée : {taille_max_octets} octets."
            ),
        )
    mime_type = detecter_type_image(contenu)
    if mime_type is None:
        raise HTTPException(
            status_code=415,
            detail="Format d'image non supporté. Seuls JPEG et PNG valides sont acceptés.",
        )
    return mime_type


def calculer_gravite(degats: list[DegatDetecte]) -> NiveauGravite:
    """
    Calcule la gravité objective à partir des dégâts détectés (grille docs/grille_gravite.md).

    La gravité finale est toujours décidée par le code métier, jamais librement par le modèle.
    """
    if not degats:
        return "leger"

    for degat in degats:
        if degat.type_degat in ("piece_cassee", "vitre_cassee"):
            return "grave"
        if degat.zone in ("pare_brise", "phare") and degat.type_degat != "rayure":
            return "grave"

    for degat in degats:
        if degat.type_degat == "bosse":
            return "moyen"

    return "leger"


def appliquer_regles_constat(
    prediction: PredictionModele,
    seuil_confiance: float,
) -> tuple[StatutDecision, str, NiveauGravite | None, bool]:
    """
    Applique les règles métier sur la prédiction normalisée du modèle.

    Retourne : (statut, raison_statut, gravite_calculee, requires_review).
    """
    if not prediction.est_voiture:
        raison = (
            prediction.raison_refus
            or "Image refusée : aucun véhicule automobile identifiable."
        )
        return "REFUSE", raison, None, False

    gravite = calculer_gravite(prediction.degats)

    # Règle 3 : savoir dire « je ne sais pas » sous le seuil de confiance
    if prediction.confiance < seuil_confiance:
        return (
            "REVUE_HUMAINE",
            (
                f"Confiance insuffisante ({prediction.confiance:.2f} < {seuil_confiance:.2f}) : "
                "dossier orienté vers une revue humaine."
            ),
            gravite,
            True,
        )

    # Règle 2 : si gravite == grave OU cout_estime > 1000 TND -> toujours EXPERT_HUMAIN
    motifs_expert: list[str] = []
    if gravite == "grave":
        motifs_expert.append("gravité grave détectée")
    if prediction.cout_estime > SEUIL_COUT_EXPERT_TND:
        motifs_expert.append(
            f"coût estimé supérieur à {SEUIL_COUT_EXPERT_TND:.0f} TND ({prediction.cout_estime:.0f} TND)"
        )

    if motifs_expert:
        return (
            "EXPERT_HUMAIN",
            "Expertise humaine obligatoire : " + " et ".join(motifs_expert) + ".",
            gravite,
            True,
        )

    return (
        "ACCEPTE",
        "Dossier simple éligible à une prise en charge standard (aide au constat).",
        gravite,
        False,
    )
