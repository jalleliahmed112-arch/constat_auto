# CHECKLIST — Projet ML Appliqué (Constat de dégâts auto)

## Points essentiels (obligatoires)

- [x] **1. Modèle derrière une API propre** : `POST /constat` avec contrat Pydantic indépendant du fournisseur (`app/schemas.py`), mode `simule` et mode `reel` via `.env`, `.env.example` fourni, `.env` dans `.gitignore`.
- [x] **2. Sortie contrainte et règle métier** : énumérations strictes (`zone`, `type_degat`, `gravite`), bornes (`cout_estime >= 0`, `0 <= confiance <= 1`), gravité calculée par le code selon `docs/grille_gravite.md`, et `EXPERT_HUMAIN` obligatoire si `gravite == grave` ou `cout_estime > 1000` TND.
- [x] **3. Savoir dire « je ne sais pas »** : `REVUE_HUMAINE` si `confiance < 0.70`, `REFUSE` avec raison si pas une voiture, tableau des seuils testés (`0.5`, `0.6`, `0.7`, `0.8` avec nombre d'erreurs et nombre de revues) dans `resultats/mesures_constat.json` et `fiche.md`.
- [x] **4. Agent avec 3 outils JSON Schema** : `chercher_bareme(piece, type_degat)`, `estimer_cout(piece, gravite)`, `trouver_garage(ville)`, boucle bornée par `max_tours=5`, aucune action non demandée.
- [x] **5. Jeu de test et script de mesure** : `data/jeu_test.json` (28 exemples : normaux, difficiles, refus) + `mesure.py` sauvegardant les métriques dans `resultats/`.
- [x] **6. Comparaison à une seule variable** : Consigne A (courte) vs Consigne B (avec grille de gravité), écart exprimé en nombre d'exemples corrigés ou cassés (`resultats/comparaison_consignes.json`).

## Bonus (après les 6 points essentiels)

- [x] **Image validée par son contenu réel** : vérification des octets magiques JPEG/PNG (pas l'extension), HTTP `413` si trop volumineux et `415` si format invalide.
- [x] **RAG avec citations et Recall@k** : documentation métier dans `docs/*.md`, découpage par sections `##`, citations des fichiers sources par l'agent, mesure `Recall@k` et `MRR` sur 10 questions annotées (`data/questions_rag.json`).
- [x] **Diagnostic des échecs** : génération de `resultats/echecs.csv` indiquant l'étape en échec (`image`, `modele`, `regle`, `recherche`, `outil`).
- [x] **Latence mesurée** : `min`, `médiane` et `max` sur 20 appels à `POST /constat` dans `resultats/latence.json`.

## Livrables finaux

- [x] Interface web simple (`Constat`, `Assistant`, `Historique`) servie par FastAPI (`app/static/`).
- [x] Tests unitaires et d'intégration (`pytest`) verts hors ligne.
- [x] `README.md` complet (installation, lancement du site, tests, `mesure.py`).
- [x] `fiche.md` d'une page (thème, mesures, seuil retenu et justification).
- [x] `SOUTENANCE.md` (plan 10 min + réponses au jury).
- [x] Dépôt Git propre avec commits réguliers.
- [ ] *(À faire par l'étudiant)* Remplacer les images de départ dans `data/photos/` par de vraies photos de voitures, renseigner `GROQ_API_KEY` dans `.env`, puis lancer `python mesure.py --mode reel --pause 16`.
