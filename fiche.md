# Fiche de décision — Constat de dégâts auto

**Module :** Machine Learning appliqué (L3 DSI — ISET Nabeul)  
**Thème :** Aide au constat de dégâts automobiles par vision multimodale, règles métier déterministes et agent outillé (RAG).  
**Important :** L'application fournit une **aide au constat**, jamais une décision d'assurance. Les barèmes et garages sont des exemples fictifs.

---

## 1. Jeu de test et protocole de mesure

- **Jeu de test (`data/jeu_test.json`)** : 28 exemples annotés (15 cas normaux : rayures, bosses, pare-brise/phare brisés, coûts > 1 000 TND ; 7 cas difficiles : flou, reflets, salissure, parking sombre, dégât minime ; 6 cas à refuser : chat, vélo, paysage, document, casque, salon).
- **Protocole :** `temperature=0.0`, sortie JSON contrainte par Pydantic (`zone`, `type_degat`, `cout_estime >= 0`, `0 <= confiance <= 1`), gravité calculée par `calculer_gravite()` (`docs/grille_gravite.md`).
- **Comparaison à une seule variable :** Consigne A (courte) contre Consigne B (incluant la grille objective de gravité).

*(Note méthodologique : les chiffres ci-dessous proviennent de l'exécution du script `mesure.py --mode simule` sur le jeu de départ ; le mode simulé valide le pipeline, les règles, les seuils, le RAG et l'agent hors ligne. Il devra être rejoué avec `--mode reel` sur les photos réelles et la clé Groq pour mesurer le modèle de vision en production.)*

---

## 2. Mesures principales (`resultats/mesures_constat.json`)

| Variante (mode simulé, n = 28) | Exactitude gravité | Exactitude type dégât | Taux bons refus | Taux revue humaine |
| --- | :---: | :---: | :---: | :---: |
| **Consigne A** (courte) | 0.773 | 0.773 | 0.833 | 0.214 |
| **Consigne B** (avec grille) | **1.000** | **1.000** | **1.000** | **0.250** |

**Écart Consigne A -> Consigne B (`resultats/comparaison_consignes.json`) :**  
`22` conservés, **`6` exemples corrigés** (`EX07`, `EX11`, `EX13`, `EX17`, `EX21`, `EX24`), **`0` exemple cassé**, soit un gain net de **+6 exemples**.

---

## 3. Choix du seuil de confiance (`SEUIL_CONFIANCE = 0.70`)

| Seuil testé | Nb d'erreurs | Nb de revues humaines | Taux de revue | Constat |
| :---: | :---: | :---: | :---: | --- |
| `0.5` | 7 | 0 | 0.000 | Trop permissif : tous les cas flous/sales passent sans contrôle. |
| `0.6` | 2 | 5 | 0.179 | Laisse encore passer des cas difficiles (`EX18`, `EX19` à 0.64). |
| **`0.7`** | **0** | **7** | **0.250** | **Meilleur compromis : 0 erreur tout en limitant les revues aux 7 cas ambigus.** |
| `0.8` | 1 | 8 | 0.286 | Trop strict : bascule `EX03` (0.76, cas sain) en revue inutile. |

**Décision :** On retient **`0.70`**. Ce seuil envoie systématiquement les photos difficiles (confiance < 0.70) vers `REVUE_HUMAINE` sans surcharger la file humaine avec des cas clairs.

---

## 4. Bonus mesurés

- **Validation binaire (413 / 415) :** Vérification des octets magiques JPEG/PNG avant tout appel au modèle.
- **RAG (`resultats/mesures_rag.json`, 10 questions) :** `Recall@1 = 0.800`, `Recall@3 = 0.900`, `Recall@5 = 0.900`, `MRR = 0.850`.
- **Agent (3 outils JSON Schema, `max_tours=5`) :** `5/5` tâches réussies (`resultats/mesures_agent.json`), aucun outil appelé sur question hors sujet.
- **Diagnostic (`resultats/echecs.csv`) :** Chaque échec identifie l'étape fautive (`image`, `modele`, `regle`, `recherche`, `outil`).
- **Latence sur 20 appels (`resultats/latence.json`, mode simulé) :** `min = 0.0 ms`, `médiane = 0.01 ms`, `max = 0.05 ms`.
