"""Agent conversationnel avec 3 outils JSON Schema, boucle max_tours=5 et citations RAG."""

import json
import re
import time
import unicodedata
from typing import Any

from app.config import GROQ_API_KEY, MODE_INFERENCE, MODELE_TEXTE
from app.outils import SCHEMAS_OUTILS, executer_outil
from app.rag import chercher_passages

CONSIGNE_AGENT = """Tu es l'assistant d'aide au constat automobile (ISET Nabeul — projet pédagogique).
Tu ne prends JAMAIS de décision d'assurance définitive : tu fournis une aide au constat uniquement.

Règles impératives :
1. Utilise UNIQUEMENT les résultats des outils et les passages documentaires fournis pour donner des montants, des règles ou des garages. N'invente jamais un tarif ou un garage.
2. Cite systématiquement les fichiers sources utilisés (ex. docs/bareme_reparation.md, docs/regles_constat.md, docs/grille_gravite.md, docs/garages_partenaires.md).
3. Rappelle que les montants du barème et les garages sont des exemples fictifs.
4. N'exécute JAMAIS d'action non demandée (n'enregistre pas et n'envoie pas de dossier).
5. Si la question sort du constat auto ou manque d'informations (ex. ville manquante pour un garage, question hors sujet comme la météo), réponds poliment sans inventer et sans appeler d'outil inutile."""


def _normaliser(texte: str) -> str:
    s = (texte or "").lower()
    return "".join(
        c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn"
    )


def _detecter_piece(q: str) -> str | None:
    correspondances = [
        ("pare_brise", ("pare-brise", "pare brise", "pare_brise", "parebrise", "vitre")),
        ("pare_chocs", ("pare-chocs", "pare chocs", "pare_chocs", "parechoc")),
        ("portiere", ("portiere", "porte")),
        ("capot", ("capot",)),
        ("aile", ("aile",)),
        ("phare", ("phare", "optique", "feu")),
    ]
    for zone, mots in correspondances:
        if any(m in q for m in mots):
            return zone
    return None


def _detecter_type_degat(q: str) -> str | None:
    if any(m in q for m in ("vitre", "pare-brise", "pare brise", "brise")) and "phare" not in q:
        if any(m in q for m in ("casse", "brise", "fissur")):
            return "vitre_cassee"
    if any(m in q for m in ("casse", "arrach", "brise", "fissur")):
        return "piece_cassee"
    if any(m in q for m in ("bosse", "enfonc", "deform")):
        return "bosse"
    if any(m in q for m in ("rayure", "erafl", "griff")):
        return "rayure"
    return None


def _detecter_gravite(q: str) -> str | None:
    if "grave" in q:
        return "grave"
    if "moyen" in q:
        return "moyen"
    if "leger" in q or "legere" in q:
        return "leger"
    return None


def _detecter_ville(q: str) -> str | None:
    for ville in ("nabeul", "tunis", "sousse", "sfax", "bizerte"):
        if re.search(rf"\b{ville}\b", q):
            return ville.capitalize()
    # Extrait aussi toute autre ville mentionnée après 'à' / 'dans' (ex. Kairouan)
    m = re.search(r"\b(?:a|dans|sur)\s+([a-z]{3,})\b", q)
    if m and m.group(1) not in {"tunisie", "proximite", "proche"}:
        return m.group(1).capitalize()
    return None


def _executer_agent_simule(
    question: str,
    passages: list[dict],
    max_tours: int = 5,
) -> dict[str, Any]:
    """Simulation déterministe hors ligne respectant le même contrat que l'agent réel."""
    q = _normaliser(question)
    appels: list[dict[str, Any]] = []
    sources_set: set[str] = {p["source"] for p in passages if p.get("score", 0) > 0.05}

    ville = _detecter_ville(q)
    piece = _detecter_piece(q)
    type_degat = _detecter_type_degat(q)
    gravite = _detecter_gravite(q)

    # Cas hors sujet évident
    if any(m in q for m in ("meteo", "recette", "football", "cours du dollar", "cinema")):
        return {
            "reponse": (
                "Cette question sort du périmètre de l'aide au constat automobile. "
                "Je peux uniquement vous renseigner sur les dégâts, le barème indicatif, "
                "les règles de décision et les garages partenaires."
            ),
            "appels": [],
            "sources": [],
            "tours": 1,
            "abandon": False,
        }

    # Tour 1 : sélection déterministe d'outil selon l'intention
    morceaux_reponse: list[str] = []

    if any(m in q for m in ("garage", "reparateur", "carrossier")):
        if ville:
            args = {"ville": ville}
            res = executer_outil("trouver_garage", args)
            appels.append({"outil": "trouver_garage", "arguments": args, "resultat": res})
            sources_set.add("docs/garages_partenaires.md")
            if res.get("trouve"):
                liste = "; ".join(
                    f"{g['nom']} ({g['adresse']}, tél. {g['telephone']})"
                    for g in res["garages"]
                )
                morceaux_reponse.append(
                    f"Garages partenaires (exemples fictifs) à {res['ville']} : {liste}."
                )
            else:
                morceaux_reponse.append(
                    f"Aucun garage partenaire répertorié à {ville}. "
                    f"Villes disponibles : {', '.join(res.get('villes_disponibles', []))}."
                )
        else:
            morceaux_reponse.append(
                "Pouvez-vous préciser la ville souhaitée (ex. Nabeul, Tunis, Sousse, Sfax ou Bizerte) "
                "pour que je recherche un garage partenaire ?"
            )
            sources_set.add("docs/garages_partenaires.md")

    if piece and type_degat:
        args = {"piece": piece, "type_degat": type_degat}
        res = executer_outil("chercher_bareme", args)
        appels.append({"outil": "chercher_bareme", "arguments": args, "resultat": res})
        sources_set.add("docs/bareme_reparation.md")
        if res.get("disponible"):
            morceaux_reponse.append(
                f"Selon le barème indicatif (exemple fictif) pour `{piece}` ({type_degat}) : "
                f"coût moyen de {res['cout_indicatif_tnd']} TND (fourchette {res['fourchette_tnd']}), "
                f"gravité associée : `{res['gravite_grille']}`."
            )
        elif res.get("message"):
            morceaux_reponse.append(res["message"])

    elif piece and gravite:
        args = {"piece": piece, "gravite": gravite}
        res = executer_outil("estimer_cout", args)
        appels.append({"outil": "estimer_cout", "arguments": args, "resultat": res})
        sources_set.add("docs/bareme_reparation.md")
        sources_set.add("docs/regles_constat.md")
        morceaux_reponse.append(
            f"Estimation (exemple fictif) pour `{piece}` en gravité `{gravite}` : "
            f"{res['cout_estime_tnd']} TND. Règle : {res['regle_appliquee']}."
        )

    # Si aucun outil appelé mais la question porte sur les règles / seuils / gravité (RAG)
    if not morceaux_reponse:
        if passages and passages[0]["score"] > 0.05:
            top = passages[0]
            extrait = top["texte"].replace("\n", " ").strip()
            morceaux_reponse.append(f"D'après {top['source']} ({top['titre']}) : {extrait}")
        else:
            morceaux_reponse.append(
                "Information insuffisante dans les documents disponibles pour répondre précisément. "
                "Merci de préciser la pièce, le type de dégât ou la ville concernée."
            )

    sources = sorted(sources_set)
    if sources:
        morceaux_reponse.append(f"Sources consultées : {', '.join(sources)}.")
    morceaux_reponse.append(
        "Rappel : il s'agit d'une aide au constat à titre indicatif, jamais d'une décision d'assurance."
    )

    tours = min(max_tours, 2 if appels else 1)
    return {
        "reponse": "\n".join(morceaux_reponse),
        "appels": appels,
        "sources": sources,
        "tours": tours,
        "abandon": False,
    }


def _message_assistant_dict(msg: Any) -> dict[str, Any]:
    """Sérialise un message assistant contenant des tool_calls pour l'historique (Atelier 5)."""
    tool_calls_dump = []
    for appel in msg.tool_calls or []:
        tool_calls_dump.append(
            {
                "id": appel.id,
                "type": "function",
                "function": {
                    "name": appel.function.name,
                    "arguments": appel.function.arguments,
                },
            }
        )
    return {
        "role": "assistant",
        "content": msg.content or "",
        "tool_calls": tool_calls_dump,
    }


def executer_agent(
    question: str,
    mode: str = MODE_INFERENCE,
    max_tours: int = 5,
) -> dict[str, Any]:
    """
    Exécute la boucle d'agent bornée par max_tours=5.

    Combine la recherche RAG sur docs/ et les 3 outils JSON Schema.
    """
    debut = time.perf_counter()
    passages = chercher_passages(question, k=3)

    if mode != "reel":
        resultat = _executer_agent_simule(question, passages, max_tours=max_tours)
        resultat["provider"] = "simule"
        resultat["model"] = "mock-agent-v1"
        resultat["latency_ms"] = round((time.perf_counter() - debut) * 1000, 1)
        return resultat

    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY absente pour l'agent en mode réel.")

    from groq import Groq

    client = Groq(api_key=GROQ_API_KEY)
    contexte_rag = "\n\n".join(
        f"[{p['id']} | {p['source']} | {p['titre']}]\n{p['texte']}" for p in passages
    )
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": CONSIGNE_AGENT},
        {
            "role": "user",
            "content": (
                f"Passages documentaires retrouvés (RAG) :\n{contexte_rag}\n\n"
                f"Question de l'utilisateur : {question}"
            ),
        },
    ]

    appels: list[dict[str, Any]] = []
    sources_set: set[str] = {p["source"] for p in passages}

    for tour in range(1, max_tours + 1):
        reponse = client.chat.completions.create(
            model=MODELE_TEXTE,
            temperature=0.0,
            messages=messages,
            tools=SCHEMAS_OUTILS,
        )
        msg = reponse.choices[0].message
        if not getattr(msg, "tool_calls", None):
            return {
                "provider": "groq",
                "model": MODELE_TEXTE,
                "latency_ms": round((time.perf_counter() - debut) * 1000, 1),
                "reponse": (msg.content or "").strip(),
                "appels": appels,
                "sources": sorted(sources_set),
                "tours": tour,
                "abandon": False,
            }

        messages.append(_message_assistant_dict(msg))
        for appel in msg.tool_calls:
            try:
                arguments = json.loads(appel.function.arguments or "{}")
            except json.JSONDecodeError:
                arguments = {}
            res_outil = executer_outil(appel.function.name, arguments)
            if isinstance(res_outil, dict):
                if "source" in res_outil:
                    sources_set.add(str(res_outil["source"]))
                for s in res_outil.get("sources", []) or []:
                    sources_set.add(str(s))
            appels.append(
                {
                    "outil": appel.function.name,
                    "arguments": arguments,
                    "resultat": res_outil,
                }
            )
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": appel.id,
                    "content": json.dumps(res_outil, ensure_ascii=False),
                }
            )

    return {
        "provider": "groq",
        "model": MODELE_TEXTE,
        "latency_ms": round((time.perf_counter() - debut) * 1000, 1),
        "reponse": "Nombre maximal de tours atteint sans conclusion finale. Merci de reformuler.",
        "appels": appels,
        "sources": sorted(sources_set),
        "tours": max_tours,
        "abandon": True,
    }
