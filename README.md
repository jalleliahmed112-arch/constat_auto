# Constat Auto — Aide au constat de dégâts automobiles

Projet individuel de fin de module **Machine Learning appliqué** (Licence 3 DSI — ISET Nabeul).

> **Avertissement** : Cet outil fournit uniquement une **aide au constat** et ne constitue **jamais une décision d'assurance**. Les montants du barème et les garages partenaires sont des exemples fictifs.

## Architecture du projet

```
constat_auto/
├── app/
│   ├── main.py            # API FastAPI (/health, /constat, /assistant, /historique)
│   ├── config.py          # Chargement des variables .env
│   ├── schemas.py         # Contrat Pydantic indépendant du fournisseur
│   ├── regles_metier.py   # Validation binaire (413/415), calcul gravité et décision
│   ├── providers.py       # MockVisionProvider (simulé) et GroqVisionProvider (réel)
│   ├── rag.py             # Découpage Markdown + index cosinus NumPy sur docs/
│   ├── outils.py          # 3 outils JSON Schema : chercher_bareme, estimer_cout, trouver_garage
│   ├── agent.py           # Boucle d'agent limitée à max_tours=5
│   ├── historique.py      # Sauvegarde JSON locale des constats
│   └── static/            # Frontend HTML/CSS/JS (Constat, Assistant, Historique)
├── docs/
│   ├── grille_gravite.md      # Grille objective (leger / moyen / grave)
│   ├── bareme_reparation.md   # Barème indicatif fictif (TND)
│   ├── regles_constat.md      # Règles ACCEPTE / EXPERT_HUMAIN / REVUE_HUMAINE / REFUSE
│   └── garages_partenaires.md # Garages fictifs (Nabeul, Tunis, Sousse, Sfax, Bizerte)
├── data/
│   ├── jeu_test.json          # 28 exemples annotés (normaux, difficiles, refus)
│   ├── photos/                # Photos de départ (à remplacer par vos vraies photos)
│   ├── questions_rag.json     # 10 questions annotées pour Recall@k
│   └── taches_agent.json      # Tâches d'évaluation de l'agent
├── resultats/                 # Sorties de mesure.py (JSON, echecs.csv, latence.json)
├── tests/                     # Suite de tests pytest
├── mesure.py                  # Script complet d'évaluation et de comparaison A/B
├── fiche.md                   # Fiche de décision d'une page
├── SOUTENANCE.md              # Plan de soutenance (10 min) et réponses au jury
└── CHECKLIST.md               # Suivi des objectifs essentiels et bonus
```

## Installation

1. Cloner le dépôt et se placer dans le dossier :
   ```bash
   cd constat_auto
   ```
2. Créer et activer un environnement virtuel (recommandé) :
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```
3. Installer les dépendances figées :
   ```bash
   python -m pip install -r requirements.txt
   ```
4. Créer le fichier `.env` à partir de `.env.example` :
   ```powershell
   Copy-Item .env.example .env
   ```
   - Pour travailler hors ligne : laissez `MODE_INFERENCE=simule`.
   - Pour appeler le modèle de vision réel (`qwen/qwen3.8-27b` sur Groq) : mettez `MODE_INFERENCE=reel` et renseignez `GROQ_API_KEY=...` dans `.env` (ne jamais committer `.env`).

## Lancement du site web et de l'API

```bash
python -m uvicorn app.main:app --reload
```

Ouvrez ensuite dans votre navigateur :
- Interface web (Constat, Assistant, Historique) : http://127.0.0.1:8000/
- Documentation interactive Swagger (`/docs`) : http://127.0.0.1:8000/docs
- Vérification de santé : http://127.0.0.1:8000/health

## Lancement des tests automatisés

```bash
python -m pytest -v
```

## Lancement des mesures et comparaisons

En mode simulé (hors ligne) :
```bash
python mesure.py --mode simule
```

En mode réel (avec clé `GROQ_API_KEY` configurée dans `.env` et pause anti-quota de 16 s entre images) :
```bash
python mesure.py --mode reel --pause 16
```

Les résultats sont enregistrés dans `resultats/` (`mesures_constat.json`, `comparaison_consignes.json`, `mesures_rag.json`, `latence.json`, `echecs.csv`, `rapport_resume.txt`).
