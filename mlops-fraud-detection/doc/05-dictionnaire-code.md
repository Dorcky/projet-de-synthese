# 05 — Dictionnaire des fonctionnalités → fichiers

> **Objectif de ce document** : répondre en 10 secondes à la question
> « *dans quel fichier se trouve telle fonctionnalité ?* ». Chaque
> fonctionnalité renvoie au(x) fichier(s), aux fonctions clés et à la commande
> qui l'exerce. Les chemins sont relatifs à la racine du dépôt.

---

## 1. Arborescence annotée

```
mlops-fraud-detection/
├── config/
│   └── config.yaml            ⚙️  TOUS les paramètres (données, modèles, seuil,
│                                  baseline, drift, app) — modifiez ici, pas dans le code
├── src/
│   ├── data/
│   │   ├── generate_data.py   📦 Données synthétiques déséquilibrées / Kaggle / mode drift
│   │   └── prepare_data.py    📦 Nettoyage, split stratifié 70/15/15, préprocesseur
│   ├── models/
│   │   ├── train.py           🤖 RF + XGBoost, pondération, seuil optimal, sélection
│   │   ├── evaluate.py        🤖 Métriques de test, figures PNG, stats de référence
│   │   ├── validate.py        🚧 GATE de baseline (échec si non atteinte)
│   │   └── report.py          📄 Rapport CML report.md
│   ├── drift/
│   │   ├── detect_drift.py    📡 PSI / KS / TV / dérive des prédictions
│   │   └── monitor.py         📡 Collecte SQLite + analyse complète + archivage
│   └── utils/
│       └── helpers.py         🧰 Constantes (variables, catégories), config, JSON,
│                                  versioning du modèle, registre
├── scripts/
│   ├── run_pipeline.py        🏭 Pipeline de bout en bout (CLI)
│   ├── check_drift.py         🏭 Surveillance drift (code 0 / 2)
│   └── monitor_performance.py 🏭 Performance sur labels réels
├── app/
│   ├── flask_app.py           🚀 Point d'entrée serveur (python / gunicorn)
│   ├── __init__.py            🧩 create_app() : routes + ModelService (rechargement à chaud)
│   ├── validation.py          🧩 Règles de validation des 12 champs
│   ├── db.py                  🧩 SQLite « Data Live » (predictions, drift_checks)
│   └── templates/index.html   🧩 Formulaire HTML de saisie
├── .github/workflows/
│   ├── ci-cd.yml              🔄 CI : tests → pipeline → gate → CML → Docker → GHCR
│   └── cd-monitor.yml         🔄 CD : cron drift → relance automatique du CI
├── tests/
│   ├── test_data.py           ✅ Tests données + préparation
│   └── test_model.py          ✅ Tests seuil, baseline, drift, API Flask
├── Dockerfile                 🐳 Image modèle + Flask (gunicorn, non-root, HEALTHCHECK)
├── Makefile                   ⌨️  raccourcis (pipeline, app, test, drift, docker…)
├── models/                    🗃️  ARTEFACTS (joblib + JSON) — cf. § 6
├── reports/                   🗃️  ARTEFACTS (report.md, metrics.json, figures/)
├── data/                      🗃️  ARTEFACTS (raw + processed)
└── db/                        🗃️  fraud_app.db (base Data Live)
```

---

## 2. Dictionnaire fonctionnalité → fichier

### 2.1 Données & préparation

| Fonctionnalité | Fichier | Fonctions clés |
|---|---|---|
| Générer des transactions synthétiques déséquilibrées (~0,7 %) | `src/data/generate_data.py` | `generate_synthetic_transactions()` |
| Profils comportementaux par classe (montants, heures, rafales…) | `src/data/generate_data.py` | `_sample_legit()`, `_sample_fraud()` |
| Bruit d'étiquette (fraudes « discrètes », légitimes « suspectes ») | `src/data/generate_data.py` | constantes `NOISE_FRAUD_DISCRETE`, `NOISE_LEGIT_SUSPECT` |
| Simuler la dérive de production | `src/data/generate_data.py` | `_apply_drift()`, paramètre `drift=True` |
| Charger le jeu Kaggle « Credit Card Fraud Detection » | `src/data/generate_data.py` | `load_kaggle_creditcard()` |
| Choisir la source (synthétique ↔ Kaggle) | `config/config.yaml` | clé `data.kaggle_csv` |
| Répartir la classe dans le DataFrame | `src/data/generate_data.py` | `generate_dataset()` |
| Nettoyer / tronquer les valeurs aberrantes | `src/data/prepare_data.py` | `clean_dataframe()` |
| Split stratifié 70/15/15 | `src/data/prepare_data.py` | `prepare_data()` |
| Préprocesseur (StandardScaler + OneHotEncoder) | `src/data/prepare_data.py` | `build_preprocessor()` |

### 2.2 Entraînement, évaluation, validation

| Fonctionnalité | Fichier | Fonctions clés |
|---|---|---|
| Instancier les modèles (paramètres du YAML) | `src/models/train.py` | `build_models()` |
| Pondération des classes | `src/models/train.py` | `class_weight="balanced"` (RF), `scale_pos_weight` (XGB) |
| Entraîner tous les candidats | `src/models/train.py` | `train_models()` |
| **Seuil de décision optimal** (F1 max, rappel ≥ 0.85) | `src/models/train.py` | `optimize_threshold()` |
| Sélectionner le meilleur modèle (F1 validation) | `src/models/train.py` | `select_best_model()` |
| Métriques d'un modèle (recall/precision/F1/matrice/AUC) | `src/models/evaluate.py` | `evaluate_model()` |
| Importance des variables (agrégée post one-hot) | `src/models/evaluate.py` | `aggregate_feature_importance()` |
| Figures PNG du rapport | `src/models/evaluate.py` | `plot_class_distribution()`, `plot_confusion_matrix()`, `plot_feature_importance()`, `plot_roc_pr_curves()` |
| Statistiques de référence du train (pour le drift) | `src/models/evaluate.py` | `build_reference_stats()` → `models/reference_stats.json` |
| **Gate de baseline** (recall ≥ 0.85, F1 ≥ 0.80, précision ≥ 0.55) | `src/models/validate.py` | `check_baseline()`, `main()` (exécutable : `python -m src.models.validate`) |
| Rapport CML (`reports/report.md`) | `src/models/report.py` | `build_report_md()`, `generate_report_file()` |
| Version `v1.x` + registre d'itérations | `src/utils/helpers.py` | `next_model_version()`, `append_registry()` |

### 2.3 Application Flask (production)

| Fonctionnalité | Fichier | Fonctions / routes |
|---|---|---|
| Démarrer le serveur | `app/flask_app.py` | `app = create_app()` (`python app/flask_app.py`, `PORT`) |
| Formulaire HTML de saisie | `app/templates/index.html` | formulaire `POST /predict` |
| Affichage du verdict (badge + jauge + seuil) | `app/templates/index.html` | bloc `result` (Jinja2) |
| Rendu des pages `/` et `/predict` | `app/__init__.py` | `index()`, `html_predict()` |
| **Validation des entrées** (bornes, types, catégories) | `app/validation.py` | `validate_transaction()`, règles `NUMERIC_RULES`, `CATEGORICAL_RULES` |
| Chargement / **rechargement à chaud** du modèle | `app/__init__.py` | classe `ModelService` (`load()`, `predict()`, `version`) |
| Prédiction JSON `POST /api/predict` | `app/__init__.py` | `api_predict()` |
| Info modèle `GET /api/model/info` | `app/__init__.py` | `model_info()` |
| Health check `GET /health` | `app/__init__.py` | `health()` |
| Simulation de trafic `POST /api/simulate/live` | `app/__init__.py` | `api_simulate()` |
| Stats live `GET /api/live/stats` | `app/__init__.py` | `api_live_stats()` |
| Performance live `GET /api/live/performance` | `app/__init__.py` | `api_live_performance()` |
| Analyse drift `POST /api/drift/check` | `app/__init__.py` | `api_drift_check()` → `src/drift/monitor.py · run_drift_check()` |
| **Relance du pipeline** `POST /api/retrain` | `app/__init__.py` | `api_retrain()` (sous-processus `run_pipeline.py --seed`) |
| **Schéma SQLite** (tables `predictions`, `drift_checks`) | `app/db.py` | constante `SCHEMA`, `init_db()` |
| Enregistrer une prédiction | `app/db.py` | `save_prediction()` |
| Statistiques agrégées | `app/db.py` | `get_stats()` |
| Labels réels disponibles | `app/db.py` | `get_labeled_predictions()` |
| Marquer un ré-entraînement post-drift | `app/db.py` | `mark_last_drift_retrain()` |
| Chemin de la base | `config/config.yaml → app.db_path` ou variable d'env `FRAUD_DB_PATH` | résolu dans `create_app()` |

### 2.4 Data Drift & monitoring (CD)

| Fonctionnalité | Fichier | Fonctions clés |
|---|---|---|
| **PSI** (variables numériques, quantiles du train) | `src/drift/detect_drift.py` | `compute_psi()`, `_numeric_psi()` |
| Test de **Kolmogorov-Smirnov** | `src/drift/detect_drift.py` | `_ks_test()` |
| Distance totale de variation (catégorielles) | `src/drift/detect_drift.py` | `_total_variation()` |
| Statut par variable (stable / warning / drift) | `src/drift/detect_drift.py` | `_status_from_psi()` |
| Détection complète (variables + taux de fraude prédit) | `src/drift/detect_drift.py` | `detect_drift()` |
| Collecte des requêtes live depuis SQLite | `src/drift/monitor.py` | `collect_live_data()` |
| Analyse complète + archivage `drift_checks` | `src/drift/monitor.py` | `run_drift_check()` |
| Surveillance CLI (**code 2** si dérive) | `scripts/check_drift.py` | `main()` |
| Performance sur labels réels | `scripts/monitor_performance.py` | `monitor_performance()`, `main()` |
| Seuils de drift (PSI 0.10/0.20, TV, α KS, ≥ 2 variables…) | `config/config.yaml` | bloc `drift` |

### 2.5 Orchestration & CI/CD

| Fonctionnalité | Fichier | Contenu clé |
|---|---|---|
| **Pipeline de bout en bout** (CLI, options `--seed`, `--fast`) | `scripts/run_pipeline.py` | `run_pipeline()`, `main()` |
| CI : tests → pipeline → gate → artefacts → **CML** → Docker → GHCR | `.github/workflows/ci-cd.yml` | jobs `train-evaluate`, `docker-package` (`needs:`) |
| CD : **cron quotidien** → drift → relance auto du CI | `.github/workflows/cd-monitor.yml` | job `drift-check` (`gh workflow run ci-cd.yml`) |
| Raccourcis (pipeline/app/test/drift/performance/docker/clean) | `Makefile` | cibles `make *` |
| Dépendances | `requirements.txt` | scikit-learn, xgboost, flask, gunicorn, joblib, pytest… |
| Image Docker (non-root, volume `/data`, HEALTHCHECK) | `Dockerfile` | `CMD gunicorn … app.flask_app:app` |

### 2.6 Configuration & utilitaires transverses

| Fonctionnalité | Fichier | Fonctions / constantes |
|---|---|---|
| Toute la configuration (data, split, models, threshold, baseline, drift, app, paths) | `config/config.yaml` | — |
| Liste et ordre des variables (`FEATURE_ORDER`) | `src/utils/helpers.py` | `NUMERIC_FEATURES`, `CATEGORICAL_FEATURES`, `FEATURE_ORDER`, `TARGET` |
| Catégories fermées | `src/utils/helpers.py` | `MERCHANT_CATEGORIES`, `TRANSACTION_TYPES` |
| Libellés français des variables | `src/utils/helpers.py` | `FEATURE_LABELS_FR` |
| Chargement YAML / JSON, création des dossiers | `src/utils/helpers.py` | `load_config()`, `ensure_dirs()`, `save_json()`, `load_json()` |
| Horodatage ISO UTC | `src/utils/helpers.py` | `utc_now_iso()` |
| Chemins absolus depuis la racine | `src/utils/helpers.py` | `PROJECT_ROOT`, `p()` |

### 2.7 Tests (pytest)

| Ce qui est testé | Fichier | Tests |
|---|---|---|
| Colonnes / ordre / valeurs manquantes / binaire / ratio de déséquilibre | `tests/test_data.py` | `test_columns_and_order`, `test_no_missing_values`, `test_target_binary`, `test_imbalance_ratio` |
| Profils fraudes ≠ légitimes, catégories valides | `tests/test_data.py` | `test_fraud_characteristics_differ`, `test_categories_in_allowed_sets` |
| Effet du mode `drift=True` | `tests/test_data.py` | `test_drift_changes_distributions` |
| Clipping des aberrations + forme du préprocesseur | `tests/test_data.py` | `test_clean_dataframe_clips_outliers`, `test_preprocessor_output_shape` |
| Seuil : contrainte rappel + fallback | `tests/test_model.py` | `test_optimize_threshold_meets_recall_constraint`, `test_optimize_threshold_fallback_maximizes_recall` |
| Gate de baseline (pass / blocage recall / blocage F1) | `tests/test_model.py` | `test_baseline_pass`, `test_baseline_blocks_low_recall`, `test_baseline_blocks_low_f1` |
| Agrégation de l'importance des variables | `tests/test_model.py` | `test_aggregate_importance` |
| PSI ≈ 0 si distributions identiques ; dérive détectée | `tests/test_model.py` | `test_psi_identical_distributions_near_zero`, `test_detect_drift_flags_shifted_data`, `test_detect_drift_stable_on_same_distribution` |
| API : health, prédictions valides, fraude évidente, refus 400 (champ manquant, hors bornes, catégorie inconnue) | `tests/test_model.py` | fixture `client` + `test_health`, `test_predict_*` |

### 2.8 Dashboard Next.js (hors `mlops-fraud-detection/`, racine du projet)

| Fonctionnalité | Fichier |
|---|---|
| Page unique à 5 onglets (en-tête : version, baseline, métriques) | `src/app/page.tsx` |
| Onglet « Vue d'ensemble » (cycle de vie) | `src/components/dashboard/overview-tab.tsx` |
| Onglet « Modèle & Métriques » (matrice, comparaison, figures) | `src/components/dashboard/metrics-tab.tsx` |
| Onglet « Pipeline CI/CD » (étapes, registre) | `src/components/dashboard/pipeline-tab.tsx` |
| Onglet « Prédiction live » (formulaire → API Flask) | `src/components/dashboard/predict-tab.tsx` |
| Onglet « Drift & CD » (simulation, analyse, ré-entraînement) | `src/components/dashboard/drift-tab.tsx` |
| Types partagés, utilitaires de formatage, composants UI | `src/components/dashboard/shared.tsx` |
| Lecture des artefacts (metrics.json, registry, report) | `src/app/api/metrics/route.ts`, `src/app/api/report/route.ts`, `src/app/api/workflow/route.ts` |
| Service des figures PNG du rapport | `src/app/api/figure/[name]/route.ts` |
| **Proxy vers l'API Flask** (port 5000) | `src/app/api/flask/[...path]/route.ts` |
| Mini-service Flask (démarrage `bun run dev`) | `mini-services/fraud-api/` (point d'entrée : `mlops-fraud-detection/app/flask_app.py`) |

---

## 3. Routes API — où les trouver

| Route | Méthode | Implémentation |
|---|---|---|
| `/` | GET | `app/__init__.py · index()` |
| `/predict` | POST | `app/__init__.py · html_predict()` |
| `/api/predict` | POST | `app/__init__.py · api_predict()` |
| `/health` | GET | `app/__init__.py · health()` |
| `/api/model/info` | GET | `app/__init__.py · model_info()` |
| `/api/simulate/live` | POST | `app/__init__.py · api_simulate()` |
| `/api/live/stats` | GET | `app/__init__.py · api_live_stats()` |
| `/api/live/performance` | GET | `app/__init__.py · api_live_performance()` |
| `/api/drift/check` | POST | `app/__init__.py · api_drift_check()` |
| `/api/retrain` | POST | `app/__init__.py · api_retrain()` |
| `/api/metrics`, `/api/report`, `/api/workflow`, `/api/figure/<nom>` | GET | routes Next.js (`src/app/api/…`) |
| `/api/flask/<chemin>` | GET/POST | proxy Next.js → Flask (`src/app/api/flask/[...path]/route.ts`) |

---

## 4. Qui produit quoi, qui consomme quoi (artefacts)

| Artefact | Produit par | Consommé par |
|---|---|---|
| `data/raw/transactions.csv` | `generate_data.py · generate_dataset()` | `prepare_data.py` |
| `data/processed/*.npy`, `feature_names.json`, `split_info.json` | `prepare_data.py · prepare_data()` | `train.py`, `evaluate.py` |
| `models/model_final.joblib` (modèle + preprocessor + seuil + métadonnées) | `run_pipeline.py` | `app/__init__.py · ModelService` |
| `models/preprocessor.joblib` | `run_pipeline.py` | drift / analyses hors ligne |
| `models/metadata.json`, `models/registry.json` | `helpers.py · next_model_version / append_registry` | dashboard (`/api/metrics`), audit |
| `models/reference_stats.json` | `evaluate.py · build_reference_stats()` | `detect_drift.py` (PSI/KS/TV) |
| `reports/metrics.json` | `run_pipeline.py` | `validate.py`, dashboard, `api_retrain` |
| `reports/report.md` + `reports/figures/*.png` | `report.py`, `evaluate.py` | CML (`ci-cd.yml`), dashboard |
| `reports/drift_report.json` | `check_drift.py` / `run_drift_check()` | alerte CML (`cd-monitor.yml`) |
| `db/fraud_app.db` | `app/db.py · save_prediction()` | `monitor.py`, `monitor_performance.py`, dashboard |

---

## 5. Recettes « je veux modifier… »

| Je veux… | Modifie | Impact |
|---|---|---|
| Changer les **seuils de baseline** | `config/config.yaml → baseline` | gate de validation + dashboard |
| Changer la **cible de rappel** du seuil | `config/config.yaml → threshold.recall_target` | `optimize_threshold()` |
| Ajuster les **hyperparamètres** RF/XGBoost | `config/config.yaml → models` | prochaine itération |
| Le **taux de fraude** / la taille du jeu | `config/config.yaml → data` | `generate_dataset()` |
| Passer au **jeu Kaggle** | `data.kaggle_csv: chemin/creditcard.csv` | `load_kaggle_creditcard()` |
| Ajouter une **variable** | `helpers.py` (`NUMERIC/CATEGORICAL_FEATURES`), `generate_data.py`, `validation.py`, formulaire `index.html`, dashboard | tout le pipeline (ré-entraînement obligatoire) |
| Durcir/assouplir le **drift** | `config/config.yaml → drift` | `detect_drift()` |
| Changer **port / base** de l'app | `config/config.yaml → app` ou variables d'env `PORT`, `FRAUD_DB_PATH` | `create_app()` |
| Modifier le **rapport CML** | `src/models/report.py · build_report_md()` | `reports/report.md`, commentaire GitHub |
| Modifier la **stratégie de relance CD** | `.github/workflows/cd-monitor.yml` | cron, conditions, alerte |

> ⚠️ Après toute modification du pipeline de données/modèle :
> relancez `python scripts/run_pipeline.py` (nouvelle itération, gate
> revalidé) — l'application rechargera le modèle au prochain
> `POST /api/retrain` ou au redémarrage.

---

## 6. Commandes de repérage rapide

```bash
# Où est définie X ? (fonctions du dépôt)
$ rg "def optimize_threshold" src/

# Où une route est-elle implémentée ?
$ rg "api/predict" app/

# Où un seuil de config est-il utilisé ?
$ rg "psi_alert" src/ scripts/

# Lancer la chaîne complète
$ python scripts/run_pipeline.py && python app/flask_app.py
```

---

**Retour** → [README de la documentation](README.md)
· [01-presentation-projet.md](01-presentation-projet.md)
· [04-methodologie-entrainement.md](04-methodologie-entrainement.md)
