# Plan de soutenance — Constat Auto (10 minutes)

## 1. Déroulé de la présentation (10 min)

### Minute 0 – 1 : Contexte et architecture
- Présenter le thème **« Constat de dégâts auto »** : aide au constat (jamais une décision d'assurance).
- Montrer le schéma d'architecture : **Navigateur (HTML/JS sans clé) -> Backend FastAPI -> Fournisseur (`simule` ou `reel` via `.env`) -> Règles métier déterministes -> Historique JSON**.
- Insister sur le contrat Pydantic indépendant du fournisseur (`app/schemas.py`) et la séparation entre prédiction du modèle et décision métier (`app/regles_metier.py`).

### Minute 1 – 4 : Démonstration en direct (4 cas clés)
Lancer `python -m uvicorn app.main:app --reload` et ouvrir `http://127.0.0.1:8000/` :
1. **Cas réussi (`ACCEPTE` puis `EXPERT_HUMAIN`)** :
   - Envoyer `data/photos/EX01_pare_chocs_rayure.jpg` -> statut `ACCEPTE`, gravité calculée `leger`, coût indicatif `180 TND`.
   - Envoyer `data/photos/EX08_pare_brise_casse.jpg` -> gravité calculée `grave` -> statut forcé à **`EXPERT_HUMAIN`** par le code (`calculer_gravite` + `appliquer_regles_constat`), même si le coût reste sous `1000 TND`.
2. **Cas refusé et cas envoyé en revue (`REFUSE` / `REVUE_HUMAINE`)** :
   - Envoyer `data/photos/EX23_hors_sujet_chat.jpg` -> statut **`REFUSE`** avec raison explicite (pas une voiture).
   - Envoyer `data/photos/EX16_photo_flou.jpg` -> confiance `0.52 < 0.70` -> statut **`REVUE_HUMAINE`** (« je ne sais pas »).
3. **Cas d'erreur gérée proprement (HTTP 415 / 413 / 503)** :
   - Envoyer un fichier texte renommé en `.jpg` -> le serveur vérifie les **octets magiques** et renvoie **HTTP 415 Unsupported Media Type** sans appeler le modèle.
   - Montrer la page **Assistant** : poser « Quel est le barème pour une rayure sur le pare-chocs ? » puis « Quel temps fait-il ? » (aucun outil appelé, aucun enregistrement sans demande) et montrer les sources citées (`docs/bareme_reparation.md`).
   - Montrer la page **Historique**.

### Minute 4 – 8 : Explication des mesures, du seuil et de la comparaison A/B
Ouvrir `resultats/rapport_resume.txt` et `fiche.md` :
- Expliquer les 4 métriques calculées par `mesure.py` sur les 28 exemples (`exactitude_gravite`, `exactitude_type_degat`, `taux_bons_refus`, `taux_revue_humaine`).
- Expliquer le **tableau des seuils (0.5, 0.6, 0.7, 0.8)** et justifier pourquoi **`0.70`** est retenu (`0` erreur pour `7` revues, alors que `0.6` laisse `2` erreurs et `0.8` crée `1` revue inutile).
- Expliquer la **comparaison à une seule variable** : Consigne A courte vs Consigne B avec la grille objective -> `+6` exemples corrigés, `0` cassé.
- Présenter brièvement les bonus : RAG (`Recall@3 = 0.900`), `resultats/echecs.csv` (diagnostic par étape), et latence sur 20 appels.

### Minute 8 – 10 : Limites et perspectives
- Rappel honnête : le mode simulé valide l'architecture et les règles hors ligne ; l'évaluation finale de précision du modèle de vision nécessite de remplacer `data/photos/` par de vraies photos et de lancer `python mesure.py --mode reel --pause 16`.

---

## 2. Réponses aux questions probables du jury

### Q1. « Comment justifiez-vous votre annotation de la gravité ? »
- Nous avons défini une **grille objective écrite avant les tests** dans `docs/grille_gravite.md` :
  - `leger` : rayure superficielle ou petite bosse, sans pièce cassée ni déformation de la tôle ;
  - `moyen` : bosse nette ou déformation de la tôle, sans pièce cassée ni vitre/phare brisé ;
  - `grave` : pièce cassée ou arrachée, vitre ou phare brisé, ou roue/châssis touché.
- Surtout, **la gravité finale n'est jamais choisie librement par le LLM** : le modèle détecte uniquement `(zone, type_degat)` dans des ensembles fermés, et notre fonction Python `calculer_gravite()` applique la grille de façon 100 % reproductible et explicable.

### Q2. « Pourquoi avoir fixé le seuil de confiance à 0.70 ? »
- Par une expérience mesurée sur les 4 seuils (`0.5`, `0.6`, `0.7`, `0.8`). Sous `0.70`, des cas difficiles (voiture sale, reflets, flou) passent en `ACCEPTE` à tort. Au-dessus (`0.80`), des dossiers clairs sont envoyés inutilement en revue humaine. `0.70` est le meilleur compromis erreurs / charge humaine.

### Q3. « Pourquoi ne pas laisser le modèle décider seul ACCEPTE ou EXPERT_HUMAIN ? »
- Un LLM reste probabiliste : s'il estime mal l'impact financier ou oublie une règle métier (ex. `cout > 1000 TND`), il risque d'accepter un dossier critique. En codant la règle dans `app/regles_metier.py`, l'obligation d'expertise humaine est garantie à 100 %.

### Q4. « Comment sécurisez-vous la clé API et les fichiers envoyés par l'utilisateur ? »
- La clé `GROQ_API_KEY` reste dans `.env` (ignoré par `.gitignore`), jamais dans le JS du navigateur ni dans Git (`.env.example` ne contient aucune valeur secrète).
- Les images sont validées par leurs **octets magiques réels** (`FF D8 FF` pour JPEG, `89 50 4E 47` pour PNG) et leur taille max (`413` / `415`), sans se fier à l'extension du fichier.

### Q5. « Que se passe-t-il si l'agent boucle ou si le modèle invente un outil / un tarif ? »
- La boucle est bornée par `max_tours=5`.
- Le modèle ne touche jamais aux données directement : il choisit un nom d'outil et des arguments JSON, et `executer_outil()` vérifie que l'outil existe et valide les paramètres (sinon renvoie `{"erreur": ...}`). Aucun outil d'écriture ou d'envoi n'est exposé sans demande explicite.
- Les réponses citent la source documentaire issue du RAG (`docs/*.md`).
