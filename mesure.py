"""Script d'évaluation complet : Constat, Seuils, Comparaison A/B, RAG, Agent, Échecs et Latence.

Usage :
    python mesure.py                # utilise MODE_INFERENCE du .env (simule par défaut)
    python mesure.py --mode simule  # force le mode simulé hors ligne
    python mesure.py --mode reel    # lance les mesures sur l'API Groq réelle
"""

import argparse
import csv
import io
import json
import statistics
import time
import unicodedata
from pathlib import Path

from app.agent import executer_agent
from app.config import (
    DOSSIER_DATA,
    DOSSIER_RESULTATS,
    MODE_INFERENCE,
    SEUIL_CONFIANCE,
    TAILLE_MAX_IMAGE_OCTETS,
)
from app.providers import (
    CONSIGNE_VISION_A,
    CONSIGNE_VISION_B,
    get_vision_provider,
)
from app.rag import chercher_passages
from app.regles_metier import appliquer_regles_constat, valider_image_binaire

RACINE = Path(__file__).resolve().parent
SEUILS_A_TESTER = [0.5, 0.6, 0.7, 0.8]


def _sans_accents(texte: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", texte.lower()) if unicodedata.category(c) != "Mn"
    )


def evaluer_vision_sur_jeu(
    jeu: list[dict],
    mode: str,
    consigne: str,
    nom_variante: str,
    pause_s: float = 0.0,
) -> tuple[dict, list[dict]]:
    """Exécute la chaîne validation image -> modèle -> règles métier sur jeu_test.json."""
    provider = get_vision_provider(mode)
    details: list[dict] = []
    echecs: list[dict] = []

    for idx, ex in enumerate(jeu):
        chemin = RACINE / ex["chemin_photo"]
        try:
            contenu = chemin.read_bytes()
            mime_type = valider_image_binaire(contenu, TAILLE_MAX_IMAGE_OCTETS)
        except Exception as exc:
            echecs.append(
                {
                    "evaluation": nom_variante,
                    "id": ex["id"],
                    "etape_echouee": "image",
                    "attendu": "image JPEG/PNG valide",
                    "obtenu": str(exc),
                    "detail": f"Échec lecture/validation binaire de {ex['chemin_photo']}",
                }
            )
            continue

        try:
            pred = provider.analyser_image(
                contenu=contenu,
                mime_type=mime_type,
                nom_fichier=chemin.name,
                consigne=consigne,
            )
        except Exception as exc:
            echecs.append(
                {
                    "evaluation": nom_variante,
                    "id": ex["id"],
                    "etape_echouee": "modele",
                    "attendu": ex["statut_attendu"],
                    "obtenu": "erreur_modele",
                    "detail": str(exc),
                }
            )
            continue

        statut, raison, gravite, requires_review = appliquer_regles_constat(
            pred, seuil_confiance=SEUIL_CONFIANCE
        )
        type_degat_pred = pred.degats[0].type_degat if pred.degats else None

        details.append(
            {
                "id": ex["id"],
                "categorie_cas": ex["categorie_cas"],
                "est_voiture_attendu": ex["est_voiture_attendu"],
                "type_degat_attendu": ex["type_degat_attendu"],
                "gravite_attendue": ex["gravite_attendue"],
                "statut_attendu": ex["statut_attendu"],
                "est_voiture_pred": pred.est_voiture,
                "type_degat_pred": type_degat_pred,
                "gravite_pred": gravite,
                "statut_pred": statut,
                "cout_estime": pred.cout_estime,
                "confiance": pred.confiance,
                "requires_review": requires_review,
                "raison": raison,
                "prediction_obj": pred,
            }
        )

        # Diagnostic d'échec par étape (image / modele / regle)
        if statut != ex["statut_attendu"]:
            if pred.est_voiture != ex["est_voiture_attendu"]:
                etape = "modele"
            elif gravite != ex["gravite_attendue"] or type_degat_pred != ex["type_degat_attendu"]:
                etape = "modele"
            else:
                etape = "regle"
            echecs.append(
                {
                    "evaluation": nom_variante,
                    "id": ex["id"],
                    "etape_echouee": etape,
                    "attendu": f"statut={ex['statut_attendu']}, gravite={ex['gravite_attendue']}, type={ex['type_degat_attendu']}",
                    "obtenu": f"statut={statut}, gravite={gravite}, type={type_degat_pred}, conf={pred.confiance}",
                    "detail": ex["description"],
                }
            )

        if pause_s > 0 and idx < len(jeu) - 1:
            time.sleep(pause_s)

    # Calcul des métriques principales
    cas_voiture = [d for d in details if d["est_voiture_attendu"]]
    cas_refus = [d for d in details if not d["est_voiture_attendu"]]
    cas_avec_degat = [d for d in cas_voiture if d["type_degat_attendu"] is not None]

    exact_gravite = (
        sum(1 for d in cas_voiture if d["gravite_pred"] == d["gravite_attendue"]) / len(cas_voiture)
        if cas_voiture
        else 0.0
    )
    exact_type_degat = (
        sum(1 for d in cas_avec_degat if d["type_degat_pred"] == d["type_degat_attendu"])
        / len(cas_avec_degat)
        if cas_avec_degat
        else 0.0
    )
    taux_bons_refus = (
        sum(1 for d in cas_refus if d["statut_pred"] == "REFUSE") / len(cas_refus)
        if cas_refus
        else 0.0
    )
    taux_revue_humaine = (
        sum(1 for d in details if d["statut_pred"] == "REVUE_HUMAINE") / len(details)
        if details
        else 0.0
    )
    exact_statut = (
        sum(1 for d in details if d["statut_pred"] == d["statut_attendu"]) / len(details)
        if details
        else 0.0
    )

    metriques = {
        "variante": nom_variante,
        "mode": mode,
        "provider": provider.name,
        "model": provider.model,
        "nb_exemples": len(details),
        "exactitude_gravite": round(exact_gravite, 4),
        "exactitude_type_degat": round(exact_type_degat, 4),
        "taux_bons_refus": round(taux_bons_refus, 4),
        "taux_revue_humaine": round(taux_revue_humaine, 4),
        "exactitude_statut": round(exact_statut, 4),
    }

    # On retire l'objet Pydantic non sérialisable avant retour
    details_json = [{k: v for k, v in d.items() if k != "prediction_obj"} for d in details]
    return {"metriques": metriques, "details_bruts": details, "details": details_json}, echecs


def evaluer_seuils(details_bruts: list[dict]) -> list[dict]:
    """Teste les seuils 0.5, 0.6, 0.7, 0.8 sur les prédictions déjà obtenues."""
    tableau = []
    for seuil in SEUILS_A_TESTER:
        nb_revues = 0
        nb_erreurs = 0
        nb_reussites = 0
        for d in details_bruts:
            statut, _, gravite, _ = appliquer_regles_constat(
                d["prediction_obj"], seuil_confiance=seuil
            )
            if statut == "REVUE_HUMAINE":
                nb_revues += 1
            # Une erreur survient si :
            # - le système valide/refuse/experte à tort (ex. un cas difficile flou passe en ACCEPTE, ou mauvais statut/gravité)
            # - OU un cas non-revue a un statut ou une gravité incorrecte
            if statut != d["statut_attendu"]:
                if not (statut == "REVUE_HUMAINE" and d["statut_attendu"] == "REVUE_HUMAINE"):
                    nb_erreurs += 1
            elif d["est_voiture_attendu"] and gravite != d["gravite_attendue"]:
                nb_erreurs += 1
            else:
                nb_reussites += 1

        tableau.append(
            {
                "seuil": seuil,
                "nb_exemples": len(details_bruts),
                "nb_revues": nb_revues,
                "taux_revue": round(nb_revues / len(details_bruts), 4) if details_bruts else 0.0,
                "nb_erreurs": nb_erreurs,
                "nb_reussites": nb_reussites,
            }
        )
    return tableau


def comparer_consignes(details_a: list[dict], details_b: list[dict]) -> dict:
    """Compare consigne A vs consigne B (une seule variable) en nombre d'exemples corrigés/cassés."""
    conserves: list[str] = []
    corriges: list[str] = []
    casses: list[str] = []
    deux_faux: list[str] = []

    for da, db in zip(details_a, details_b):
        ok_a = (da["statut_pred"] == da["statut_attendu"]) and (
            not da["est_voiture_attendu"] or da["gravite_pred"] == da["gravite_attendue"]
        )
        ok_b = (db["statut_pred"] == db["statut_attendu"]) and (
            not db["est_voiture_attendu"] or db["gravite_pred"] == db["gravite_attendue"]
        )
        if ok_a and ok_b:
            conserves.append(da["id"])
        elif not ok_a and ok_b:
            corriges.append(da["id"])
        elif ok_a and not ok_b:
            casses.append(da["id"])
        else:
            deux_faux.append(da["id"])

    return {
        "variable_testee": "Consigne A (courte) vs Consigne B (avec grille de gravite)",
        "nb_exemples": len(details_a),
        "conserves": len(conserves),
        "corriges": len(corriges),
        "casses": len(casses),
        "deux_faux": len(deux_faux),
        "ecart_net_exemples": len(corriges) - len(casses),
        "ids_corriges": corriges,
        "ids_casses": casses,
        "ids_deux_faux": deux_faux,
    }


def evaluer_rag(questions_rag: list[dict]) -> tuple[dict, list[dict]]:
    """Calcule Recall@1, Recall@3, Recall@5 et MRR sur les 10 questions RAG annotées."""
    r1 = r3 = r5 = 0
    mrr_total = 0.0
    details = []
    echecs = []

    for q in questions_rag:
        passages = chercher_passages(q["question"], k=5)
        rang_trouve = None
        for idx, p in enumerate(passages, start=1):
            source_ok = p["source"] in q["sources_attendues"]
            titre_norm = _sans_accents(p["titre"])
            mot_ok = any(_sans_accents(m) in titre_norm for m in q["mots_cles_titre"])
            if source_ok and mot_ok:
                rang_trouve = idx
                break

        if rang_trouve is not None:
            if rang_trouve <= 1:
                r1 += 1
            if rang_trouve <= 3:
                r3 += 1
            if rang_trouve <= 5:
                r5 += 1
            mrr_total += 1.0 / rang_trouve
        else:
            echecs.append(
                {
                    "evaluation": "rag",
                    "id": q["id"],
                    "etape_echouee": "recherche",
                    "attendu": f"{q['sources_attendues']} ({q['mots_cles_titre']})",
                    "obtenu": ", ".join(f"{p['source']}:{p['titre']}" for p in passages[:3]),
                    "detail": q["question"],
                }
            )

        details.append(
            {
                "id": q["id"],
                "question": q["question"],
                "rang_trouve": rang_trouve,
                "top3": [{"id": p["id"], "source": p["source"], "titre": p["titre"], "score": p["score"]} for p in passages[:3]],
            }
        )

    n = len(questions_rag) or 1
    return {
        "nb_questions": len(questions_rag),
        "recall_at_1": round(r1 / n, 4),
        "recall_at_3": round(r3 / n, 4),
        "recall_at_5": round(r5 / n, 4),
        "mrr": round(mrr_total / n, 4),
        "details": details,
    }, echecs


def evaluer_agent_taches(taches: list[dict], mode: str) -> tuple[dict, list[dict]]:
    """Évalue les 3 outils JSON Schema et la sécurité sur des tâches annotées."""
    reussites = 0
    echecs = []
    details = []

    for t in taches:
        res = executer_agent(t["question"], mode=mode, max_tours=5)
        outils_appeles = [a["outil"] for a in res["appels"]]
        outils_ok = outils_appeles == t["outils_attendus"]
        rep_norm = _sans_accents(res["reponse"])
        faits_ok = all(_sans_accents(f) in rep_norm for f in t["faits_attendus"])
        ok = outils_ok and faits_ok
        if ok:
            reussites += 1
        else:
            echecs.append(
                {
                    "evaluation": "agent",
                    "id": t["id"],
                    "etape_echouee": "outil" if not outils_ok else "modele",
                    "attendu": f"outils={t['outils_attendus']}, faits={t['faits_attendus']}",
                    "obtenu": f"outils={outils_appeles}",
                    "detail": t["question"],
                }
            )
        details.append(
            {
                "id": t["id"],
                "outils_attendus": t["outils_attendus"],
                "outils_appeles": outils_appeles,
                "outils_ok": outils_ok,
                "faits_ok": faits_ok,
                "tours": res["tours"],
            }
        )

    return {
        "nb_taches": len(taches),
        "taches_reussies": reussites,
        "taux_reussite": round(reussites / len(taches), 4) if taches else 0.0,
        "details": details,
    }, echecs


def mesurer_latence_20_appels(jeu: list[dict], mode: str, pause_s: float = 0.0) -> dict:
    """Mesure min, médiane et max sur 20 appels complets du pipeline /constat (Atelier 1)."""
    chemin_exemple = RACINE / jeu[0]["chemin_photo"]
    octets = chemin_exemple.read_bytes()
    provider = get_vision_provider(mode)

    latences_ms: list[float] = []
    for idx in range(20):
        debut = time.perf_counter()
        mime_type = valider_image_binaire(octets, TAILLE_MAX_IMAGE_OCTETS)
        pred = provider.analyser_image(
            contenu=octets,
            mime_type=mime_type,
            nom_fichier=chemin_exemple.name,
            consigne=CONSIGNE_VISION_B,
        )
        appliquer_regles_constat(pred, seuil_confiance=SEUIL_CONFIANCE)
        duree = (time.perf_counter() - debut) * 1000
        latences_ms.append(round(duree, 2))
        if pause_s > 0 and idx < 19:
            time.sleep(pause_s)

    return {
        "nb_appels": len(latences_ms),
        "mode": mode,
        "min_ms": round(min(latences_ms), 2) if latences_ms else 0.0,
        "mediane_ms": round(statistics.median(latences_ms), 2) if latences_ms else 0.0,
        "max_ms": round(max(latences_ms), 2) if latences_ms else 0.0,
        "moyenne_ms": round(statistics.mean(latences_ms), 2) if latences_ms else 0.0,
        "latences_ms": latences_ms,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Évaluation complète Constat Auto")
    parser.add_argument(
        "--mode",
        choices=["simule", "reel"],
        default=MODE_INFERENCE,
        help="Mode d'inférence à évaluer (simule ou reel)",
    )
    parser.add_argument(
        "--pause",
        type=float,
        default=0.0,
        help="Pause en secondes entre appels API (utile en mode réel)",
    )
    args = parser.parse_args()

    DOSSIER_RESULTATS.mkdir(parents=True, exist_ok=True)
    jeu = json.loads((DOSSIER_DATA / "jeu_test.json").read_text(encoding="utf-8"))
    questions_rag = json.loads((DOSSIER_DATA / "questions_rag.json").read_text(encoding="utf-8"))
    taches_agent = json.loads((DOSSIER_DATA / "taches_agent.json").read_text(encoding="utf-8"))

    # 1. Évaluation Consigne A vs Consigne B (une seule variable)
    res_a, echecs_a = evaluer_vision_sur_jeu(
        jeu, mode=args.mode, consigne=CONSIGNE_VISION_A, nom_variante="consigne_A", pause_s=args.pause
    )
    res_b, echecs_b = evaluer_vision_sur_jeu(
        jeu, mode=args.mode, consigne=CONSIGNE_VISION_B, nom_variante="consigne_B", pause_s=args.pause
    )

    # 2. Tableau de seuils sur la variante retenue (Consigne B)
    tableau_seuils = evaluer_seuils(res_b["details_bruts"])

    # 3. Comparaison A vs B
    comparaison = comparer_consignes(res_a["details_bruts"], res_b["details_bruts"])

    # 4. Évaluation RAG (10 questions)
    res_rag, echecs_rag = evaluer_rag(questions_rag)

    # 5. Évaluation Agent
    res_agent, echecs_agent = evaluer_agent_taches(taches_agent, mode=args.mode)

    # 6. Latence sur 20 appels
    latence = mesurer_latence_20_appels(jeu, mode=args.mode, pause_s=args.pause)

    # Sauvegardes JSON dans resultats/
    (DOSSIER_RESULTATS / "mesures_constat.json").write_text(
        json.dumps(
            {
                "metriques_consigne_B": res_b["metriques"],
                "metriques_consigne_A": res_a["metriques"],
                "tableau_seuils": tableau_seuils,
                "seuil_retenu": SEUIL_CONFIANCE,
                "details_consigne_B": res_b["details"],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    (DOSSIER_RESULTATS / "comparaison_consignes.json").write_text(
        json.dumps(comparaison, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    (DOSSIER_RESULTATS / "mesures_rag.json").write_text(
        json.dumps(res_rag, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    (DOSSIER_RESULTATS / "mesures_agent.json").write_text(
        json.dumps(res_agent, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    (DOSSIER_RESULTATS / "latence.json").write_text(
        json.dumps(latence, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # Sauvegarde du diagnostic des échecs dans resultats/echecs.csv
    tous_echecs = echecs_b + echecs_a + echecs_rag + echecs_agent
    with (DOSSIER_RESULTATS / "echecs.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["evaluation", "id", "etape_echouee", "attendu", "obtenu", "detail"],
        )
        writer.writeheader()
        writer.writerows(tous_echecs)

    # Affichage clair et sauvegarde du résumé texte
    mb = res_b["metriques"]
    ma = res_a["metriques"]
    lignes = [
        f"=== MESURES CONSTAT AUTO (mode={args.mode}, n={mb['nb_exemples']}) ===",
        f"Consigne B (retenue) -> exactitude_gravite={mb['exactitude_gravite']:.3f} | "
        f"exactitude_type_degat={mb['exactitude_type_degat']:.3f} | "
        f"taux_bons_refus={mb['taux_bons_refus']:.3f} | "
        f"taux_revue_humaine={mb['taux_revue_humaine']:.3f}",
        f"Consigne A (courte)  -> exactitude_gravite={ma['exactitude_gravite']:.3f} | "
        f"exactitude_type_degat={ma['exactitude_type_degat']:.3f} | "
        f"taux_bons_refus={ma['taux_bons_refus']:.3f} | "
        f"taux_revue_humaine={ma['taux_revue_humaine']:.3f}",
        "",
        "=== TABLEAU DES SEUILS (0.5 / 0.6 / 0.7 / 0.8) ===",
        "seuil | nb_erreurs | nb_revues | taux_revue",
    ]
    for row in tableau_seuils:
        lignes.append(
            f"{row['seuil']:<5} | {row['nb_erreurs']:<10} | {row['nb_revues']:<9} | {row['taux_revue']:.3f}"
        )

    lignes.extend(
        [
            "",
            "=== COMPARAISON A UNE VARIABLE (Consigne A -> Consigne B) ===",
            f"conserves={comparaison['conserves']}, corriges={comparaison['corriges']}, "
            f"casses={comparaison['casses']}, deux_faux={comparaison['deux_faux']}, "
            f"ecart_net={comparaison['ecart_net_exemples']} exemple(s)",
            f"IDs corrigés : {comparaison['ids_corriges']} | IDs cassés : {comparaison['ids_casses']}",
            "",
            "=== BONUS RAG (10 questions) ===",
            f"Recall@1={res_rag['recall_at_1']:.3f} | Recall@3={res_rag['recall_at_3']:.3f} | "
            f"Recall@5={res_rag['recall_at_5']:.3f} | MRR={res_rag['mrr']:.3f}",
            "",
            "=== BONUS AGENT (5 tâches) ===",
            f"Tâches réussies : {res_agent['taches_reussies']}/{res_agent['nb_taches']} ({res_agent['taux_reussite']:.3f})",
            "",
            "=== BONUS LATENCE (20 appels POST /constat) ===",
            f"min={latence['min_ms']} ms | mediane={latence['mediane_ms']} ms | max={latence['max_ms']} ms",
            "",
            f"Diagnostic des échecs : {len(tous_echecs)} ligne(s) écrite(s) dans resultats/echecs.csv",
        ]
    )
    rapport = "\n".join(lignes)
    (DOSSIER_RESULTATS / "rapport_resume.txt").write_text(rapport, encoding="utf-8")
    print(rapport)


if __name__ == "__main__":
    main()
