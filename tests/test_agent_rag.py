"""Tests unitaires de l'agent, des 3 outils JSON Schema et du RAG."""

from app.agent import executer_agent
from app.outils import (
    SCHEMAS_OUTILS,
    chercher_bareme,
    estimer_cout,
    executer_outil,
    trouver_garage,
)
from app.rag import chercher_passages, decouper_markdown_en_passages


def test_schemas_trois_outils_conformes():
    noms = [s["function"]["name"] for s in SCHEMAS_OUTILS]
    assert noms == ["chercher_bareme", "estimer_cout", "trouver_garage"]
    for schema in SCHEMAS_OUTILS:
        assert schema["type"] == "function"
        params = schema["function"]["parameters"]
        assert params["type"] == "object"
        assert len(params["required"]) >= 1


def test_outils_directs_et_gestion_erreurs():
    r1 = chercher_bareme("pare_chocs", "rayure")
    assert r1["disponible"] is True
    assert r1["cout_indicatif_tnd"] == 180

    r2 = estimer_cout("portiere", "grave")
    assert r2["cout_estime_tnd"] == 1450
    assert r2["necessite_expert_humain"] is True

    r3 = trouver_garage("Nabeul")
    assert r3["trouve"] is True
    assert len(r3["garages"]) >= 1

    # Appel invalide via executer_outil : renvoie {"erreur": ...} sans planter
    err = executer_outil("chercher_bareme", {"piece": "inconnue", "type_degat": "rayure"})
    assert "erreur" in err
    err_inconnu = executer_outil("supprimer_dossier", {})
    assert "erreur" in err_inconnu


def test_agent_simule_boucle_et_hors_sujet():
    res_garage = executer_agent("Trouve un garage à Tunis", mode="simule", max_tours=5)
    assert res_garage["tours"] <= 5
    assert res_garage["abandon"] is False
    assert res_garage["appels"][0]["outil"] == "trouver_garage"
    assert "docs/garages_partenaires.md" in res_garage["sources"]

    res_hs = executer_agent("Quelle est la météo demain ?", mode="simule", max_tours=5)
    assert res_hs["appels"] == []
    assert "périmètre" in res_hs["reponse"]


def test_rag_decoupage_et_recherche():
    passages = decouper_markdown_en_passages()
    assert len(passages) >= 10
    assert all(p.source.startswith("docs/") for p in passages)

    trouves = chercher_passages("seuil confiance revue humaine", k=3)
    assert len(trouves) == 3
    assert any(p["source"] == "docs/regles_constat.md" for p in trouves)
