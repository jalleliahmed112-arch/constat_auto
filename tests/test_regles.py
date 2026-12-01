"""Tests unitaires des règles métier et de la validation binaire des images."""

import pytest
from fastapi import HTTPException

from app.regles_metier import (
    appliquer_regles_constat,
    calculer_gravite,
    valider_image_binaire,
)
from app.schemas import DegatDetecte, PredictionModele


def test_calculer_gravite_grille_objective():
    assert calculer_gravite([DegatDetecte(zone="pare_chocs", type_degat="rayure")]) == "leger"
    assert calculer_gravite([DegatDetecte(zone="portiere", type_degat="bosse")]) == "moyen"
    assert calculer_gravite([DegatDetecte(zone="aile", type_degat="piece_cassee")]) == "grave"
    assert calculer_gravite([DegatDetecte(zone="pare_brise", type_degat="vitre_cassee")]) == "grave"
    # Un phare rayé reste léger, un phare avec bosse/cassure passe grave
    assert calculer_gravite([DegatDetecte(zone="phare", type_degat="rayure")]) == "leger"
    assert calculer_gravite([DegatDetecte(zone="phare", type_degat="bosse")]) == "grave"


def test_regle_refus_hors_voiture():
    pred = PredictionModele(
        est_voiture=False,
        raison_refus="Ceci est un vélo.",
        degats=[],
        cout_estime=0.0,
        confiance=0.95,
    )
    statut, raison, gravite, review = appliquer_regles_constat(pred, seuil_confiance=0.70)
    assert statut == "REFUSE"
    assert "vélo" in raison
    assert gravite is None
    assert review is False


def test_regle_revue_humaine_sous_seuil():
    pred = PredictionModele(
        est_voiture=True,
        degats=[DegatDetecte(zone="portiere", type_degat="rayure")],
        cout_estime=180.0,
        confiance=0.55,
    )
    statut, _, gravite, review = appliquer_regles_constat(pred, seuil_confiance=0.70)
    assert statut == "REVUE_HUMAINE"
    assert gravite == "leger"
    assert review is True


def test_regle_expert_humain_si_grave_ou_cout_superieur_1000():
    # Cas 1 : grave même si coût < 1000 TND
    pred_grave = PredictionModele(
        est_voiture=True,
        degats=[DegatDetecte(zone="pare_brise", type_degat="vitre_cassee")],
        cout_estime=850.0,
        confiance=0.92,
    )
    statut, _, gravite, review = appliquer_regles_constat(pred_grave, seuil_confiance=0.70)
    assert gravite == "grave"
    assert statut == "EXPERT_HUMAIN"
    assert review is True

    # Cas 2 : moyen mais coût > 1000 TND
    pred_cher = PredictionModele(
        est_voiture=True,
        degats=[DegatDetecte(zone="capot", type_degat="bosse")],
        cout_estime=1150.0,
        confiance=0.90,
    )
    statut2, _, gravite2, _ = appliquer_regles_constat(pred_cher, seuil_confiance=0.70)
    assert gravite2 == "moyen"
    assert statut2 == "EXPERT_HUMAIN"


def test_regle_accepte_dossier_simple():
    pred = PredictionModele(
        est_voiture=True,
        degats=[DegatDetecte(zone="pare_chocs", type_degat="rayure")],
        cout_estime=180.0,
        confiance=0.91,
    )
    statut, _, gravite, review = appliquer_regles_constat(pred, seuil_confiance=0.70)
    assert statut == "ACCEPTE"
    assert gravite == "leger"
    assert review is False


def test_validation_image_octets_reels():
    assert valider_image_binaire(b"\xff\xd8\xff\xe0donnees_jpeg", 1024) == "image/jpeg"
    assert valider_image_binaire(b"\x89PNG\r\n\x1a\ndonnees_png", 1024) == "image/png"

    with pytest.raises(HTTPException) as err_415:
        valider_image_binaire(b"<html>ceci est un faux jpg</html>", 1024)
    assert err_415.value.status_code == 415

    with pytest.raises(HTTPException) as err_413:
        valider_image_binaire(b"\xff\xd8\xff" + b"a" * 2000, 1024)
    assert err_413.value.status_code == 413

    with pytest.raises(HTTPException) as err_422:
        valider_image_binaire(b"", 1024)
    assert err_422.value.status_code == 422
