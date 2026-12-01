"""Les 3 outils de l'agent décrits en JSON Schema (style Atelier 5)."""

import unicodedata
from typing import Any

from app.schemas import (
    GRAVITES_AUTORISEES,
    TYPES_DEGAT_AUTORISES,
    ZONES_AUTORISEES,
)

# Barème structuré (valeurs fictives d'exemple alignées avec docs/bareme_reparation.md)
BAREME_REPARATION: dict[tuple[str, str], dict[str, Any]] = {
    ("pare_chocs", "rayure"): {"cout_tnd": 180, "fourchette": "140 - 220 TND", "gravite": "leger"},
    ("pare_chocs", "bosse"): {"cout_tnd": 420, "fourchette": "350 - 500 TND", "gravite": "moyen"},
    ("pare_chocs", "piece_cassee"): {"cout_tnd": 1150, "fourchette": "950 - 1400 TND", "gravite": "grave"},
    ("portiere", "rayure"): {"cout_tnd": 220, "fourchette": "170 - 280 TND", "gravite": "leger"},
    ("portiere", "bosse"): {"cout_tnd": 650, "fourchette": "500 - 800 TND", "gravite": "moyen"},
    ("portiere", "piece_cassee"): {"cout_tnd": 1450, "fourchette": "1200 - 1800 TND", "gravite": "grave"},
    ("portiere", "vitre_cassee"): {"cout_tnd": 520, "fourchette": "420 - 650 TND", "gravite": "grave"},
    ("capot", "rayure"): {"cout_tnd": 260, "fourchette": "200 - 320 TND", "gravite": "leger"},
    ("capot", "bosse"): {"cout_tnd": 780, "fourchette": "650 - 950 TND", "gravite": "moyen"},
    ("capot", "piece_cassee"): {"cout_tnd": 1600, "fourchette": "1350 - 1950 TND", "gravite": "grave"},
    ("aile", "rayure"): {"cout_tnd": 200, "fourchette": "150 - 250 TND", "gravite": "leger"},
    ("aile", "bosse"): {"cout_tnd": 540, "fourchette": "450 - 680 TND", "gravite": "moyen"},
    ("aile", "piece_cassee"): {"cout_tnd": 1100, "fourchette": "900 - 1350 TND", "gravite": "grave"},
    ("pare_brise", "rayure"): {"cout_tnd": 150, "fourchette": "110 - 200 TND", "gravite": "leger"},
    ("pare_brise", "vitre_cassee"): {"cout_tnd": 950, "fourchette": "800 - 1200 TND", "gravite": "grave"},
    ("phare", "rayure"): {"cout_tnd": 120, "fourchette": "90 - 160 TND", "gravite": "leger"},
    ("phare", "piece_cassee"): {"cout_tnd": 850, "fourchette": "700 - 1050 TND", "gravite": "grave"},
    ("phare", "vitre_cassee"): {"cout_tnd": 850, "fourchette": "700 - 1050 TND", "gravite": "grave"},
    ("autre", "rayure"): {"cout_tnd": 160, "fourchette": "120 - 210 TND", "gravite": "leger"},
    ("autre", "bosse"): {"cout_tnd": 480, "fourchette": "380 - 600 TND", "gravite": "moyen"},
    ("autre", "piece_cassee"): {"cout_tnd": 1350, "fourchette": "1100 - 1650 TND", "gravite": "grave"},
}

COUT_PAR_PIECE_GRAVITE: dict[tuple[str, str], int] = {
    ("pare_chocs", "leger"): 180,
    ("pare_chocs", "moyen"): 420,
    ("pare_chocs", "grave"): 1150,
    ("portiere", "leger"): 220,
    ("portiere", "moyen"): 650,
    ("portiere", "grave"): 1450,
    ("capot", "leger"): 260,
    ("capot", "moyen"): 780,
    ("capot", "grave"): 1600,
    ("aile", "leger"): 200,
    ("aile", "moyen"): 540,
    ("aile", "grave"): 1100,
    ("pare_brise", "leger"): 150,
    ("pare_brise", "moyen"): 950,
    ("pare_brise", "grave"): 950,
    ("phare", "leger"): 120,
    ("phare", "moyen"): 850,
    ("phare", "grave"): 850,
    ("autre", "leger"): 160,
    ("autre", "moyen"): 480,
    ("autre", "grave"): 1350,
}

GARAGES_PARTENAIRES: dict[str, list[dict[str, str]]] = {
    "nabeul": [
        {
            "nom": "Garage El Amen Nabeul (exemple fictif)",
            "adresse": "Avenue Habib Bourguiba, Nabeul",
            "specialite": "Carrosserie, peinture, pare-chocs",
            "telephone": "72 000 101",
        },
        {
            "nom": "Atelier Cap Bon Auto (exemple fictif)",
            "adresse": "Route de Tunis Km 2, Nabeul",
            "specialite": "Vitrage, pare-brise, optiques",
            "telephone": "72 000 202",
        },
    ],
    "tunis": [
        {
            "nom": "Carrosserie Carthage (exemple fictif)",
            "adresse": "ZI Charguia 1, Tunis",
            "specialite": "Tôlerie lourde, châssis, peinture",
            "telephone": "71 000 303",
        },
        {
            "nom": "Centre Vitrage Lac (exemple fictif)",
            "adresse": "Les Berges du Lac 2, Tunis",
            "specialite": "Pare-brise, phares, capteurs",
            "telephone": "71 000 404",
        },
    ],
    "sousse": [
        {
            "nom": "Sahel Carrosserie Express (exemple fictif)",
            "adresse": "Route de Ceinture, Sousse",
            "specialite": "Débosselage sans peinture, rayures",
            "telephone": "73 000 505",
        }
    ],
    "sfax": [
        {
            "nom": "Sud Auto Réparation (exemple fictif)",
            "adresse": "Route de Gabès Km 3, Sfax",
            "specialite": "Carrosserie complète, pièces détachées",
            "telephone": "74 000 606",
        }
    ],
    "bizerte": [
        {
            "nom": "Nord Auto Service (exemple fictif)",
            "adresse": "Avenue de l'Environnement, Bizerte",
            "specialite": "Carrosserie et optique",
            "telephone": "72 000 707",
        }
    ],
}


def _normaliser_cle(valeur: str) -> str:
    """Normalise une chaîne (minuscules, sans accents) pour les recherches tolérantes."""
    s = (valeur or "").strip().lower()
    return "".join(
        c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn"
    )


def chercher_bareme(piece: str, type_degat: str) -> dict[str, Any]:
    """Renvoie le barème indicatif fictif pour une pièce et un type de dégât."""
    p = _normaliser_cle(piece).replace(" ", "_").replace("-", "_")
    t = _normaliser_cle(type_degat).replace(" ", "_").replace("-", "_")
    if p not in ZONES_AUTORISEES:
        return {
            "erreur": f"Pièce invalide '{piece}'. Valeurs autorisées : {', '.join(ZONES_AUTORISEES)}."
        }
    if t not in TYPES_DEGAT_AUTORISES:
        return {
            "erreur": f"Type de dégât invalide '{type_degat}'. Valeurs autorisées : {', '.join(TYPES_DEGAT_AUTORISES)}."
        }
    entree = BAREME_REPARATION.get((p, t))
    if not entree:
        return {
            "piece": p,
            "type_degat": t,
            "disponible": False,
            "message": f"Aucune ligne spécifique pour ({p}, {t}) dans le barème exemple ; une évaluation manuelle est conseillée.",
            "source": "docs/bareme_reparation.md",
        }
    return {
        "piece": p,
        "type_degat": t,
        "disponible": True,
        "cout_indicatif_tnd": entree["cout_tnd"],
        "fourchette_tnd": entree["fourchette"],
        "gravite_grille": entree["gravite"],
        "exemple_fictif": True,
        "source": "docs/bareme_reparation.md",
    }


def estimer_cout(piece: str, gravite: str) -> dict[str, Any]:
    """Estime le coût de réparation en TND selon la pièce et le niveau de gravité."""
    p = _normaliser_cle(piece).replace(" ", "_").replace("-", "_")
    g = _normaliser_cle(gravite)
    if p not in ZONES_AUTORISEES:
        return {
            "erreur": f"Pièce invalide '{piece}'. Valeurs autorisées : {', '.join(ZONES_AUTORISEES)}."
        }
    if g not in GRAVITES_AUTORISEES:
        return {
            "erreur": f"Gravité invalide '{gravite}'. Valeurs autorisées : {', '.join(GRAVITES_AUTORISEES)}."
        }
    cout = COUT_PAR_PIECE_GRAVITE[(p, g)]
    necessite_expert = (g == "grave") or (cout > 1000)
    return {
        "piece": p,
        "gravite": g,
        "cout_estime_tnd": cout,
        "necessite_expert_humain": necessite_expert,
        "regle_appliquee": (
            "EXPERT_HUMAIN obligatoire si gravite=grave ou cout > 1000 TND"
            if necessite_expert
            else "Dossier simple envisageable (sous réserve de confiance suffisante)"
        ),
        "exemple_fictif": True,
        "sources": ["docs/bareme_reparation.md", "docs/regles_constat.md"],
    }


def trouver_garage(ville: str) -> dict[str, Any]:
    """Recherche les garages partenaires fictifs dans une ville tunisienne."""
    v = _normaliser_cle(ville)
    if not v:
        return {"erreur": "Veuillez préciser le nom d'une ville (ex. Nabeul, Tunis)."}
    garages = GARAGES_PARTENAIRES.get(v)
    if not garages:
        return {
            "ville": ville.strip(),
            "trouve": False,
            "garages": [],
            "villes_disponibles": sorted(k.capitalize() for k in GARAGES_PARTENAIRES),
            "source": "docs/garages_partenaires.md",
        }
    return {
        "ville": v.capitalize(),
        "trouve": True,
        "garages": garages,
        "exemple_fictif": True,
        "source": "docs/garages_partenaires.md",
    }


def _schema(
    nom: str,
    description: str,
    proprietes: dict[str, Any],
    requis: list[str],
) -> dict[str, Any]:
    """Construit un descripteur d'outil au format JSON Schema OpenAI/Groq (Atelier 5)."""
    return {
        "type": "function",
        "function": {
            "name": nom,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": proprietes,
                "required": requis,
            },
        },
    }


SCHEMAS_OUTILS: list[dict[str, Any]] = [
    _schema(
        "chercher_bareme",
        "Consulte le barème indicatif (exemples fictifs en TND) pour une pièce et un type de dégât précis. "
        "À utiliser quand l'utilisateur demande le tarif d'une réparation spécifique (ex. rayure sur pare-chocs, vitre cassée).",
        {
            "piece": {
                "type": "string",
                "enum": list(ZONES_AUTORISEES),
                "description": "Zone du véhicule touchée",
            },
            "type_degat": {
                "type": "string",
                "enum": list(TYPES_DEGAT_AUTORISES),
                "description": "Type de dégât observé",
            },
        },
        ["piece", "type_degat"],
    ),
    _schema(
        "estimer_cout",
        "Calcule une estimation de coût en TND et indique si un expert humain est requis selon la pièce et la gravité (leger, moyen, grave). "
        "À utiliser quand l'utilisateur donne une pièce et un niveau de gravité.",
        {
            "piece": {
                "type": "string",
                "enum": list(ZONES_AUTORISEES),
                "description": "Zone du véhicule touchée",
            },
            "gravite": {
                "type": "string",
                "enum": list(GRAVITES_AUTORISEES),
                "description": "Gravité issue de la grille objective",
            },
        },
        ["piece", "gravite"],
    ),
    _schema(
        "trouver_garage",
        "Recherche les garages partenaires (exemples fictifs) dans une ville donnée (ex. Nabeul, Tunis, Sousse). "
        "À utiliser uniquement lorsque l'utilisateur demande un garage ou un réparateur dans une ville.",
        {
            "ville": {
                "type": "string",
                "description": "Nom de la ville recherchée, ex. Nabeul",
            }
        },
        ["ville"],
    ),
]

REGISTRE_OUTILS = {
    "chercher_bareme": chercher_bareme,
    "estimer_cout": estimer_cout,
    "trouver_garage": trouver_garage,
}


def executer_outil(nom: str, arguments: Any) -> dict[str, Any]:
    """
    Exécute un outil autorisé par notre code Python et transforme toute erreur en JSON lisible.

    Aucune action d'écriture ou d'envoi de dossier n'existe sans demande explicite.
    """
    if nom not in REGISTRE_OUTILS:
        return {"erreur": f"Outil inconnu ou non autorisé : {nom}"}
    if not isinstance(arguments, dict):
        return {"erreur": "Arguments invalides : un objet JSON est attendu."}
    fonction = REGISTRE_OUTILS[nom]
    try:
        return fonction(**arguments)
    except TypeError as exc:
        return {"erreur": f"Arguments invalides pour {nom} : {exc}"}
    except Exception as exc:
        return {"erreur": f"Erreur lors de l'exécution de {nom} : {exc}"}
