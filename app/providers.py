"""Fournisseurs de vision (mode simulé déterministe et mode réel Groq)."""

import base64
import hashlib
import json
from typing import Protocol

from app.config import GROQ_API_KEY, MODELE_VISION
from app.schemas import (
    DegatDetecte,
    PredictionModele,
    TYPES_DEGAT_AUTORISES,
    ZONES_AUTORISEES,
)

# Consigne A : courte (utilisée pour la comparaison à une variable)
CONSIGNE_VISION_A = """Analyse cette image de sinistre automobile.
Réponds uniquement en JSON valide avec exactement cette structure :
{
  "est_voiture": true ou false,
  "raison_refus": string ou null,
  "degats": [{"zone": "...", "type_degat": "...", "description": "..."}],
  "cout_estime": nombre >= 0 en TND,
  "confiance": nombre entre 0.0 et 1.0,
  "resume_modele": "court résumé"
}
Valeurs autorisées pour zone : pare_chocs, portiere, capot, aile, pare_brise, phare, autre.
Valeurs autorisées pour type_degat : rayure, bosse, piece_cassee, vitre_cassee.
Si l'image n'est pas une voiture, mets est_voiture à false et explique raison_refus."""

# Consigne B : enrichie avec la grille de gravité objective (comparée à A)
CONSIGNE_VISION_B = """Tu es un assistant d'aide au constat automobile en Tunisie.
Analyse attentivement l'image envoyée et réponds UNIQUEMENT par un objet JSON valide :
{
  "est_voiture": true ou false,
  "raison_refus": string ou null,
  "degats": [{"zone": "...", "type_degat": "...", "description": "..."}],
  "cout_estime": nombre >= 0 en TND,
  "confiance": nombre entre 0.0 et 1.0,
  "resume_modele": "court résumé en français"
}

Règles strictes d'annotation :
- zone autorisée : pare_chocs, portiere, capot, aile, pare_brise, phare, autre.
- type_degat autorisé :
  * rayure : rayure superficielle ou éraflure, sans pièce cassée ni déformation de tôle.
  * bosse : bosse nette ou déformation de la tôle, sans pièce cassée ni vitre touchée.
  * piece_cassee : pièce cassée, fissurée, déchirée ou arrachée, ou roue/châssis touché.
  * vitre_cassee : vitre, pare-brise ou optique/phare brisé.
- Si l'image n'est pas une voiture (paysage, objet, document, animal, vélo), mets est_voiture=false, degats=[], cout_estime=0, et indique raison_refus.
- Si la photo est floue, très sale, sombre ou pleine de reflets rendant le dégât incertain, baisse confiance sous 0.65."""


class VisionProvider(Protocol):
    """Interface commune à tous les fournisseurs d'analyse d'image."""

    name: str
    model: str

    def analyser_image(
        self,
        contenu: bytes,
        mime_type: str,
        nom_fichier: str = "",
        consigne: str = CONSIGNE_VISION_B,
    ) -> PredictionModele: ...


def data_url_image(contenu: bytes, mime_type: str) -> str:
    """Encode les octets d'une image en data URL base64 (Atelier 3)."""
    b64 = base64.b64encode(contenu).decode("ascii")
    return f"data:{mime_type};base64,{b64}"


def parser_prediction_json(texte_json: str) -> PredictionModele:
    """
    Parse et normalise strictement la réponse JSON d'un modèle de vision.

    Lève ValueError si le JSON est cassé ou contient des valeurs hors nomenclature.
    """
    try:
        brut = json.loads(texte_json)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Réponse JSON invalide du modèle : {exc}") from exc

    if not isinstance(brut, dict):
        raise ValueError("La réponse du modèle n'est pas un objet JSON.")

    est_voiture = bool(brut.get("est_voiture", False))
    raison_refus = brut.get("raison_refus")
    if raison_refus is not None:
        raison_refus = str(raison_refus).strip() or None

    degats_valides: list[DegatDetecte] = []
    for item in brut.get("degats") or []:
        if not isinstance(item, dict):
            raise ValueError("Format de dégât invalide dans la réponse JSON.")
        zone = str(item.get("zone", "")).strip().lower()
        type_degat = str(item.get("type_degat", "")).strip().lower()
        if zone not in ZONES_AUTORISEES:
            raise ValueError(f"Zone hors nomenclature : {zone!r}")
        if type_degat not in TYPES_DEGAT_AUTORISES:
            raise ValueError(f"Type de dégât hors nomenclature : {type_degat!r}")
        degats_valides.append(
            DegatDetecte(
                zone=zone,  # type: ignore[arg-type]
                type_degat=type_degat,  # type: ignore[arg-type]
                description=str(item.get("description", "")).strip(),
            )
        )

    try:
        cout_estime = float(brut.get("cout_estime", 0.0))
        confiance = float(brut.get("confiance", 0.0))
    except (TypeError, ValueError) as exc:
        raise ValueError("cout_estime ou confiance non numérique.") from exc

    if cout_estime < 0:
        raise ValueError(f"cout_estime négatif interdit : {cout_estime}")
    if not (0.0 <= confiance <= 1.0):
        raise ValueError(f"confiance hors [0, 1] : {confiance}")

    return PredictionModele(
        est_voiture=est_voiture,
        raison_refus=raison_refus,
        degats=degats_valides,
        cout_estime=round(cout_estime, 2),
        confiance=round(confiance, 4),
        resume_modele=str(brut.get("resume_modele", "")).strip(),
    )


class MockVisionProvider:
    """
    Fournisseur simulé déterministe (hors ligne).

    Permet de développer, démontrer et tester toute l'application et ses règles
    sans dépendre d'une clé API ni du réseau.
    """

    name = "simule"
    model = "mock-vision-v1"

    def analyser_image(
        self,
        contenu: bytes,
        mime_type: str,
        nom_fichier: str = "",
        consigne: str = CONSIGNE_VISION_B,
    ) -> PredictionModele:
        """Produit une prédiction déterministe selon le nom indicatif ou le hash des octets."""
        nom = (nom_fichier or "").lower()
        est_consigne_courte = consigne == CONSIGNE_VISION_A

        # Cas hors voiture (REFUSE)
        if any(mot in nom for mot in ("hors_sujet", "chat", "velo", "paysage", "document", "non_voiture")):
            # Avec la consigne A courte, une photo de vélo ou jouet peut parfois être mal interprétée
            if est_consigne_courte and "velo" in nom:
                return PredictionModele(
                    est_voiture=True,
                    degats=[DegatDetecte(zone="autre", type_degat="rayure", description="Objet métallique détecté.")],
                    cout_estime=160.0,
                    confiance=0.55,
                    resume_modele="Confusion vélo/véhicule sous consigne courte.",
                )
            return PredictionModele(
                est_voiture=False,
                raison_refus="Image hors périmètre : aucun véhicule détecté sur la photo.",
                degats=[],
                cout_estime=0.0,
                confiance=0.95,
                resume_modele="Objet ou scène sans véhicule automobile.",
            )

        # Cas ambigus / difficiles -> faible confiance (REVUE_HUMAINE)
        if any(mot in nom for mot in ("flou", "reflet", "sale", "sombre", "ambigu", "faible", "minime")):
            confiance = 0.72 if (est_consigne_courte and "reflet" in nom) else (
                0.64 if ("sale" in nom or "minime" in nom) else 0.52
            )
            type_d = "bosse" if (est_consigne_courte and "reflet" in nom) else "rayure"
            return PredictionModele(
                est_voiture=True,
                degats=[
                    DegatDetecte(
                        zone="portiere",
                        type_degat=type_d,  # type: ignore[arg-type]
                        description="Trace incertaine gênée par la qualité de la prise de vue.",
                    )
                ],
                cout_estime=220.0,
                confiance=confiance,
                resume_modele="Dégât peu lisible (flou, reflet ou salissure).",
            )

        # Cas grave : pare-brise ou vitre cassée
        if any(mot in nom for mot in ("pare_brise", "parebrise", "vitre")):
            return PredictionModele(
                est_voiture=True,
                degats=[
                    DegatDetecte(
                        zone="pare_brise",
                        type_degat="vitre_cassee",
                        description="Fissure importante sur le pare-brise.",
                    )
                ],
                cout_estime=950.0,
                confiance=0.91,
                resume_modele="Pare-brise brisé nécessitant remplacement.",
            )

        # Cas grave : phare brisé (sous consigne A, parfois confondu avec rayure optique)
        if "phare" in nom:
            type_d = "rayure" if (est_consigne_courte and "optique" in nom) else "piece_cassee"
            return PredictionModele(
                est_voiture=True,
                degats=[
                    DegatDetecte(
                        zone="phare",
                        type_degat=type_d,  # type: ignore[arg-type]
                        description="Optique avant touchée.",
                    )
                ],
                cout_estime=850.0,
                confiance=0.89,
                resume_modele="Bloc optique endommagé.",
            )

        # Cas grave : pièce cassée ou coût > 1000 TND
        if any(mot in nom for mot in ("grave", "cassee", "casse", "arrache", "chassis")):
            type_d = "bosse" if (est_consigne_courte and "fissure" in nom) else "piece_cassee"
            return PredictionModele(
                est_voiture=True,
                degats=[
                    DegatDetecte(
                        zone="pare_chocs",
                        type_degat=type_d,  # type: ignore[arg-type]
                        description="Pare-chocs fissuré et partiellement arraché.",
                    )
                ],
                cout_estime=1250.0 if type_d == "piece_cassee" else 750.0,
                confiance=0.93,
                resume_modele="Rupture de pièce avec coût élevé.",
            )

        # Cas moyen mais coût > 1000 TND (teste la règle cout > 1000 -> EXPERT_HUMAIN)
        if "cout_eleve" in nom or "cher" in nom:
            return PredictionModele(
                est_voiture=True,
                degats=[
                    DegatDetecte(
                        zone="capot",
                        type_degat="bosse",
                        description="Déformation étendue du capot et de l'aile.",
                    ),
                    DegatDetecte(
                        zone="aile",
                        type_degat="bosse",
                        description="Tôle enfoncée sur l'aile avant.",
                    ),
                ],
                cout_estime=1320.0,
                confiance=0.88,
                resume_modele="Double bosse coûteuse sans pièce cassée.",
            )

        # Cas moyen standard (ACCEPTE)
        if any(mot in nom for mot in ("bosse", "moyen", "portiere", "capot", "aile")):
            zone = "portiere" if "portiere" in nom else ("capot" if "capot" in nom else ("aile" if "aile" in nom else "pare_chocs"))
            # Exemple où la consigne B peut sur-réagir légèrement sur un mot-clé 'profonde'
            type_d = "rayure" if (est_consigne_courte and "legere_bosse" in nom) else "bosse"
            return PredictionModele(
                est_voiture=True,
                degats=[
                    DegatDetecte(
                        zone=zone,  # type: ignore[arg-type]
                        type_degat=type_d,  # type: ignore[arg-type]
                        description=f"Enfoncement net de la tôle sur {zone}.",
                    )
                ],
                cout_estime=540.0,
                confiance=0.86,
                resume_modele=f"Déformation modérée sur {zone}.",
            )

        # Cas léger explicite
        if any(mot in nom for mot in ("rayure", "leger", "pare_chocs")):
            conf = 0.76 if "limite" in nom else 0.92
            return PredictionModele(
                est_voiture=True,
                degats=[
                    DegatDetecte(
                        zone="pare_chocs",
                        type_degat="rayure",
                        description="Rayure superficielle sur le pare-chocs.",
                    )
                ],
                cout_estime=180.0,
                confiance=conf,
                resume_modele="Rayure légère sur pare-chocs.",
            )

        # Fallback déterministe basé sur le hash SHA-256 des octets de l'image
        digest = hashlib.sha256(contenu).digest()[0] % 4
        if digest == 0:
            return PredictionModele(
                est_voiture=True,
                degats=[DegatDetecte(zone="pare_chocs", type_degat="rayure", description="Rayure superficielle détectée.")],
                cout_estime=180.0,
                confiance=0.90,
                resume_modele="Rayure superficielle sur pare-chocs.",
            )
        if digest == 1:
            return PredictionModele(
                est_voiture=True,
                degats=[DegatDetecte(zone="portiere", type_degat="bosse", description="Bosse nette sur la portière.")],
                cout_estime=650.0,
                confiance=0.84,
                resume_modele="Bosse modérée sur portière.",
            )
        if digest == 2:
            return PredictionModele(
                est_voiture=True,
                degats=[DegatDetecte(zone="aile", type_degat="rayure", description="Trace légère peu contrastée.")],
                cout_estime=200.0,
                confiance=0.58,
                resume_modele="Confiance modérée sur l'image.",
            )
        return PredictionModele(
            est_voiture=True,
            degats=[DegatDetecte(zone="phare", type_degat="piece_cassee", description="Optique cassée.")],
            cout_estime=850.0,
            confiance=0.89,
            resume_modele="Phare brisé détecté.",
        )


class GroqVisionProvider:
    """Fournisseur réel utilisant l'API multimodale Groq (ex. qwen/qwen3.8-27b)."""

    name = "groq"

    def __init__(self, api_key: str = GROQ_API_KEY, model: str = MODELE_VISION):
        if not api_key:
            raise RuntimeError("GROQ_API_KEY absente pour le mode réel.")
        from groq import Groq  # import paresseux (Atelier 1)

        self.model = model
        self.client = Groq(api_key=api_key)

    def analyser_image(
        self,
        contenu: bytes,
        mime_type: str,
        nom_fichier: str = "",
        consigne: str = CONSIGNE_VISION_B,
    ) -> PredictionModele:
        """Envoie l'image en base64 data URL au modèle de vision Groq."""
        url = data_url_image(contenu, mime_type)
        reponse = self.client.chat.completions.create(
            model=self.model,
            temperature=0.0,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": consigne},
                        {"type": "image_url", "image_url": {"url": url}},
                    ],
                }
            ],
        )
        texte = reponse.choices[0].message.content or ""
        return parser_prediction_json(texte)


def get_vision_provider(mode: str) -> VisionProvider:
    """Sélectionne le fournisseur de vision selon MODE_INFERENCE."""
    if mode == "reel":
        return GroqVisionProvider()
    return MockVisionProvider()
