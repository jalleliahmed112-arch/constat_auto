"""Contrat d'API Pydantic indépendant du fournisseur de modèle."""

from typing import Any, Literal

from pydantic import BaseModel, Field

ZONES_AUTORISEES = (
    "pare_chocs",
    "portiere",
    "capot",
    "aile",
    "pare_brise",
    "phare",
    "autre",
)

TYPES_DEGAT_AUTORISES = (
    "rayure",
    "bosse",
    "piece_cassee",
    "vitre_cassee",
)

GRAVITES_AUTORISEES = ("leger", "moyen", "grave")
STATUTS_AUTORISES = ("ACCEPTE", "EXPERT_HUMAIN", "REVUE_HUMAINE", "REFUSE")

ZoneDegat = Literal[
    "pare_chocs",
    "portiere",
    "capot",
    "aile",
    "pare_brise",
    "phare",
    "autre",
]
TypeDegat = Literal["rayure", "bosse", "piece_cassee", "vitre_cassee"]
NiveauGravite = Literal["leger", "moyen", "grave"]
StatutDecision = Literal["ACCEPTE", "EXPERT_HUMAIN", "REVUE_HUMAINE", "REFUSE"]


class DegatDetecte(BaseModel):
    """Un dégât élémentaire localisé sur une zone du véhicule."""

    zone: ZoneDegat
    type_degat: TypeDegat
    description: str = ""


class PredictionModele(BaseModel):
    """Sortie normalisée issue d'un fournisseur (simulé ou réel), avant règles métier."""

    est_voiture: bool
    raison_refus: str | None = None
    degats: list[DegatDetecte] = Field(default_factory=list)
    cout_estime: float = Field(ge=0.0)
    confiance: float = Field(ge=0.0, le=1.0)
    resume_modele: str = ""


class ConstatPhotoResult(BaseModel):
    """Détail d'analyse pour une photo envoyée dans un dossier."""

    nom_fichier: str
    mime_type: str
    taille_octets: int
    est_voiture: bool
    degats: list[DegatDetecte]
    cout_estime: float = Field(ge=0.0)
    confiance: float = Field(ge=0.0, le=1.0)
    resume_modele: str = ""


class ConstatResponse(BaseModel):
    """Réponse finale renvoyée par POST /constat, indépendante du fournisseur."""

    id: str
    date_creation: str
    provider: str
    model: str
    latency_ms: float = Field(ge=0.0)
    est_voiture: bool
    statut: StatutDecision
    raison_statut: str
    requires_review: bool
    gravite: NiveauGravite | None = None
    degats: list[DegatDetecte] = Field(default_factory=list)
    cout_estime: float = Field(ge=0.0)
    confiance: float = Field(ge=0.0, le=1.0)
    details_photos: list[ConstatPhotoResult] = Field(default_factory=list)
    avertissement: str = (
        "Outil d'aide au constat uniquement — ne constitue jamais une décision d'assurance."
    )


class AgentRequest(BaseModel):
    """Requête utilisateur envoyée à l'assistant conversationnel."""

    question: str = Field(min_length=2, max_length=1500)


class AppelOutilTrace(BaseModel):
    """Trace d'un appel d'outil exécuté par notre code Python."""

    outil: str
    arguments: dict[str, Any]
    resultat: dict[str, Any]


class AgentResponse(BaseModel):
    """Réponse structurée de l'assistant avec traçabilité des outils et des sources."""

    provider: str
    model: str
    latency_ms: float = Field(ge=0.0)
    reponse: str
    appels: list[AppelOutilTrace] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    tours: int = Field(ge=1)
    abandon: bool = False
    avertissement: str = (
        "Outil d'aide au constat uniquement — ne constitue jamais une décision d'assurance."
    )
