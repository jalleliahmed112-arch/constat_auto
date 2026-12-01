"""Tests d'intégration de l'API FastAPI et des routes en mode simulé hors ligne."""

import io

from fastapi import HTTPException, UploadFile
from fastapi.responses import FileResponse
from PIL import Image
from pydantic import ValidationError
import pytest

from app import main as app_main
from app.schemas import AgentRequest


def _creer_upload(nom: str, fmt: str = "JPEG") -> UploadFile:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(80, 100, 140)).save(buf, format=fmt)
    buf.seek(0)
    return UploadFile(file=buf, filename=nom)


@pytest.fixture(autouse=True)
def isoler_historique(tmp_path, monkeypatch):
    """Isole l'historique dans un fichier temporaire pendant les tests."""
    fichier_hist = tmp_path / "historique_test.json"
    monkeypatch.setattr("app.historique.FICHIER_HISTORIQUE", fichier_hist)
    monkeypatch.setattr(
        app_main,
        "enregistrer_constat",
        lambda constat: __import__("app.historique", fromlist=["enregistrer_constat"]).enregistrer_constat(
            constat, chemin=fichier_hist
        ),
    )
    monkeypatch.setattr(
        app_main,
        "charger_historique",
        lambda: __import__("app.historique", fromlist=["charger_historique"]).charger_historique(
            chemin=fichier_hist
        ),
    )


def test_routes_et_openapi_enregistres():
    schema = app_main.app.openapi()
    chemins = set(schema["paths"].keys())
    assert {"/health", "/constat", "/assistant", "/historique"}.issubset(chemins)

    rep_accueil = app_main.accueil()
    assert isinstance(rep_accueil, FileResponse)

    rep_health = app_main.health()
    assert rep_health["status"] == "ok"
    assert rep_health["mode"] == "simule"


def test_constat_accepte_rayure():
    res = app_main.creer_constat(image=_creer_upload("pare_chocs_rayure.jpg", "JPEG"))
    assert res.statut == "ACCEPTE"
    assert res.gravite == "leger"
    assert res.requires_review is False
    assert res.provider == "simule"


def test_constat_expert_humain_pare_brise():
    res = app_main.creer_constat(image=_creer_upload("pare_brise_casse.png", "PNG"))
    assert res.statut == "EXPERT_HUMAIN"
    assert res.gravite == "grave"


def test_constat_revue_humaine_flou():
    res = app_main.creer_constat(image=_creer_upload("photo_flou.jpg", "JPEG"))
    assert res.statut == "REVUE_HUMAINE"
    assert res.requires_review is True


def test_constat_refus_hors_voiture():
    res = app_main.creer_constat(image=_creer_upload("hors_sujet_chat.jpg", "JPEG"))
    assert res.statut == "REFUSE"
    assert res.est_voiture is False
    assert res.gravite is None


def test_constat_multi_photos_et_historique():
    res = app_main.creer_constat(
        images=[
            _creer_upload("pare_chocs_rayure.jpg", "JPEG"),
            _creer_upload("portiere_bosse.png", "PNG"),
        ]
    )
    assert len(res.details_photos) == 2
    assert res.gravite == "moyen"

    hist = app_main.lire_historique()
    assert hist["total"] == 1
    assert hist["items"][0]["id"] == res.id


def test_constat_erreurs_415_413_422(monkeypatch):
    # Faux JPEG avec extension .jpg -> 415
    faux = UploadFile(file=io.BytesIO(b"TEXTE_NON_IMAGE"), filename="faux.jpg")
    with pytest.raises(HTTPException) as err_415:
        app_main.creer_constat(image=faux)
    assert err_415.value.status_code == 415

    # Fichier trop volumineux -> 413
    monkeypatch.setattr(app_main, "TAILLE_MAX_IMAGE_OCTETS", 100)
    with pytest.raises(HTTPException) as err_413:
        app_main.creer_constat(image=_creer_upload("trop_grand.jpg", "JPEG"))
    assert err_413.value.status_code == 413

    # Aucune image -> 422
    with pytest.raises(HTTPException) as err_422:
        app_main.creer_constat(images=None, image=None)
    assert err_422.value.status_code == 422


def test_assistant_api_et_validation():
    res = app_main.poser_question_assistant(
        AgentRequest(question="Quel est le barème pour une rayure sur le pare_chocs ?")
    )
    assert "180" in res.reponse
    assert res.appels[0].outil == "chercher_bareme"
    assert "docs/bareme_reparation.md" in res.sources

    with pytest.raises(ValidationError):
        AgentRequest(question="a")
