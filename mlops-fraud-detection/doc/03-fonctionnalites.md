# 03 — Les fonctionnalités de l'application

> **Objectif de ce document** : lister *tout ce que sait faire* l'application,
> fonctionnalité par fonctionnalité, avec pour chacune : à quoi ça sert,
> comment l'utiliser et où c'est implémenté (le détail complet des fichiers
> et fonctions se trouve dans [05-dictionnaire-code.md](05-dictionnaire-code.md)).

Les fonctionnalités sont regroupées en **4 familles** :

- **A. Prédiction en production** (ce que voit l'utilisateur final)
- **B. Pipeline ML / CI** (ce que fait la machine à chaque push)
- **C. Maintenance intelligente / CD** (drift, performance, ré-entraînement)
- **D. Qualité, packaging & supervision**

---

## A. Prédiction en production

### A1 — Saisie d'une transaction par formulaire
- **À quoi ça sert** : permettre à un opérateur (ou un testeur) d'évaluer une
  transaction en 30 secondes, sans écrire une ligne de code.
- **Comment l'utiliser** : ouvrir `http://localhost:5000`, remplir les 12
  champs (valeurs pré-remplies), cliquer sur « Analyser la transaction ».
- **Où c'est implémenté** : `app/templates/index.html` (UI),
  `app/__init__.py` routes `/` et `/predict`.

### A2 — Validation stricte des entrées
- **À quoi ça sert** : ne **jamais** présenter de données aberrantes au
  modèle — champs requis, types, bornes métier réalistes, catégories fermées.
- **Comment l'utiliser** : automatique ; les erreurs s'affichent en clair
  (UI) ou reviennent en HTTP 400 avec `details` (API).
- **Où c'est implémenté** : `app/validation.py · validate_transaction()`
  (règles dans `NUMERIC_RULES` / `CATEGORICAL_RULES`).

### A3 — Prédiction avec verdict + score de probabilité + seuil
- **À quoi ça sert** : renvoyer une décision exploitable —
  `Légitime` / `Frauduleuse` — **plus** la probabilité de fraude et le seuil
  appliqué, pour juger la confiance du modèle.
- **Comment l'utiliser** : automatique à chaque prédiction (UI ou API).
- **Où c'est implémenté** : `app/__init__.py · ModelService.predict()`
  (préprocesseur → `predict_proba` → comparaison au seuil appris).

### A4 — API JSON d'intégration
- **À quoi ça sert** : brancher un SI bancaire, un script ou un dashboard sur
  le modèle sans passer par l'interface.
- **Comment l'utiliser** : `POST /api/predict` (JSON complet des 12 champs) ;
  `GET /api/model/info` pour connaître algorithme, seuil et variables attendues.
- **Où c'est implémenté** : `app/__init__.py` (`api_predict`, `model_info`).

### A5 — Journalisation « Data Live » (SQLite)
- **À quoi ça sert** : conserver **chaque requête de production** (payload
  complet, prédiction, probabilité, version du modèle, label réel si
  disponible). C'est la matière première du monitoring.
- **Comment l'utiliser** : transparent ; la base est `db/fraud_app.db`
  (surchargeable via `FRAUD_DB_PATH`), deux tables : `predictions` et
  `drift_checks`.
- **Où c'est implémenté** : `app/db.py` (`init_db`, `save_prediction`,
  `get_stats`, `get_labeled_predictions`, `mark_last_drift_retrain`).

### A6 — Health check
- **À quoi ça sert** : sonder le service (load balancer, Docker HEALTHCHECK,
  smoke test CI).
- **Comment l'utiliser** : `GET /health` → statut, modèle chargé ou non,
  version, horodatage.
- **Où c'est implémenté** : `app/__init__.py · health()` ; utilisé par le
  `Dockerfile` et par `.github/workflows/ci-cd.yml` (smoke test).

---

## B. Pipeline ML / CI

### B1 — Génération de données déséquilibrées (ou jeu Kaggle)
- **À quoi ça sert** : disposer d'un jeu d'entraînement réaliste (~0,7 % de
  fraudes) sans dépendance externe dans la CI, ou utiliser le jeu public
  Kaggle « Credit Card Fraud Detection ».
- **Comment l'utiliser** : automatique dans le pipeline ; option
  `data.kaggle_csv` dans `config/config.yaml` pour la source Kaggle ;
  paramètre `drift=True` pour simuler la dérive de production.
- **Où c'est implémenté** : `src/data/generate_data.py`
  (`generate_synthetic_transactions`, `load_kaggle_creditcard`,
  `generate_dataset`).

### B2 — Préparation des données (nettoyage, split stratifié, prétraitement)
- **À quoi ça sert** : garantir des données propres, un découpage
  reproductible 70/15/15 **stratifié** (même taux de fraude partout) et un
  prétraitement cohérent entre entraînement et production.
- **Où c'est implémenté** : `src/data/prepare_data.py`
  (`clean_dataframe`, `build_preprocessor` — StandardScaler + OneHotEncoder,
  `prepare_data`).

### B3 — Entraînement comparé Random Forest / XGBoost
- **À quoi ça sert** : entraîner les deux candidats avec **pondération des
  classes** (`class_weight="balanced"`, `scale_pos_weight`) et retenir le
  meilleur sur le F1 de validation.
- **Où c'est implémenté** : `src/models/train.py`
  (`build_models`, `train_models`, `select_best_model`) ; hyperparamètres
  dans `config/config.yaml → models`.

### B4 — Recherche du seuil de décision optimal
- **À quoi ça sert** : régler le curseur probabilité → décision pour
  **maximiser le F1 sous contrainte de rappel ≥ 0.85** sur la validation —
  l'astuce clé qui rend le rappel élevé compatible avec une précision
  acceptable.
- **Où c'est implémenté** : `src/models/train.py · optimize_threshold()`
  (grille `threshold.search_*` de `config.yaml`, fallback « rappel max »).

### B5 — Évaluation automatisée sur le test isolé
- **À quoi ça sert** : produire les chiffres officiels (recall, precision,
  F1 par classe, matrice de confusion, ROC-AUC, PR-AUC, FN/FP) et les
  **figures** du rapport CML.
- **Où c'est implémenté** : `src/models/evaluate.py`
  (`evaluate_model`, `plot_class_distribution`, `plot_confusion_matrix`,
  `plot_feature_importance`, `plot_roc_pr_curves`,
  `build_reference_stats` — ces dernières servent au drift).

### B6 — Gate de baseline (verrou qualité)
- **À quoi ça sert** : **échouer** si recall_fraud < 0.85, F1 < 0.80 ou
  precision < 0.55 → aucun modèle médiocre n'est empaqueté ni déployé.
- **Comment l'utiliser** : automatique (le pipeline sort en erreur) ;
  exécutable seul via `python -m src.models.validate`.
- **Où c'est implémenté** : `src/models/validate.py · check_baseline()`,
  `main()` ; seuils dans `config/config.yaml → baseline`.

### B7 — Rapport CML (`report.md` + figures)
- **À quoi ça sert** : publier sur chaque push / PR un commentaire GitHub
  avec matrice de confusion, métriques, importance des variables et courbes
  ROC/PR — la traçabilité exigée par le cahier des charges.
- **Où c'est implémenté** : `src/models/report.py`
  (`build_report_md`, `generate_report_file`) ;
  publication par `.github/workflows/ci-cd.yml` (étapes `cml publish` /
  `cml send-comment`).

### B8 — Versioning & registre d'itérations
- **À quoi ça sert** : tracer chaque itération (version `v1.x`, date, seed,
  algorithme retenu, métriques, motif de relance) pour l'audit et le
  rollback.
- **Où c'est implémenté** : `src/utils/helpers.py`
  (`next_model_version`, `append_registry`) → `models/metadata.json` et
  `models/registry.json`.

---

## C. Maintenance intelligente / CD

### C1 — Détection du Data Drift (entrées + prédictions)
- **À quoi ça sert** : détecter que les transactions de production
  s'écartent des données d'entraînement — **numériques** : PSI (quantiles du
  train) + test de Kolmogorov-Smirnov ; **catégorielles** : distance totale
  de variation ; **prédictions** : dérive du taux de fraude prédit (> 50 %
  relatif). Statuts par variable : `stable` / `warning` / `drift`.
- **Comment l'utiliser** : `python scripts/check_drift.py` (code 0 = stable,
  2 = dérive), `POST /api/drift/check` ou l'onglet « Drift & CD ».
- **Où c'est implémenté** : `src/drift/detect_drift.py`
  (`compute_psi`, `_numeric_psi`, `_ks_test`, `_total_variation`,
  `detect_drift`) ; `src/drift/monitor.py` (`collect_live_data`,
  `run_drift_check`) ; seuils dans `config/config.yaml → drift`.

### C2 — Suivi de performance sur labels réels
- **À quoi ça sert** : mesurer la performance *réelle* du modèle quand les
  fraudes sont confirmées (investigations) — rappel/précision/F1 live et
  matrice de confusion.
- **Comment l'utiliser** : `python scripts/monitor_performance.py`,
  `GET /api/live/performance`.
- **Où c'est implémenté** : `scripts/monitor_performance.py ·
  monitor_performance()` ; `app/__init__.py · api_live_performance()`.

### C3 — Relance automatique du pipeline (boucle CD)
- **À quoi ça sert** : fermer la boucle — dérive détectée ⇒ nouveau cycle
  d'entraînement/déploiement sans intervention humaine.
- **Trois chemins équivalents** :
  1. **CI GitHub** : `cd-monitor.yml` (cron quotidien) →
     `scripts/check_drift.py` renvoie 2 → `gh workflow run ci-cd.yml -f
     retrain_reason="Data drift…"` + commentaire CML d'alerte ;
  2. **API** : `POST /api/retrain` (l'app relance `run_pipeline.py`,
     recharge le modèle à chaud et marque la base) ;
  3. **Manuel** : `make pipeline` ou `python scripts/run_pipeline.py --seed N`.
- **Où c'est implémenté** : `scripts/check_drift.py · main()` ;
  `.github/workflows/cd-monitor.yml` ; `app/__init__.py · api_retrain()`
  (avec `database.mark_last_drift_retrain`).

### C4 — Rechargement à chaud du modèle
- **À quoi ça sert** : mettre la nouvelle version du modèle en service
  **sans redémarrer** l'application après un ré-entraînement.
- **Où c'est implémenté** : `app/__init__.py · ModelService` (verrou
  thread-safe, `load()`).

### C5 — Simulation de trafic de production
- **À quoi ça sert** : remplir la base Data Live avec un trafic réaliste
  (normal ou **dérivé**) pour démontrer/valider toute la boucle de
  monitoring sans attendre de vraies transactions.
- **Comment l'utiliser** : `POST /api/simulate/live`
  `{"n":300, "drift":false, "drift_level":1.0, "fraud_ratio":0.05}`
  (borné à 5 000 par appel), ou boutons de l'onglet « Drift & CD ».
- **Où c'est implémenté** : `app/__init__.py · api_simulate()` (s'appuie sur
  `generate_data.py` avec `drift=True`).

---

## D. Qualité, packaging & supervision

### D1 — Packaging Docker conditionné à la validation
- **À quoi ça sert** : une image reproductible **modèle + API** (python
  3.11-slim, gunicorn, utilisateur non root, volume `/data`, HEALTHCHECK),
  construite **uniquement si la baseline est atteinte** (`needs:
  train-evaluate` dans le workflow).
- **Comment l'utiliser** : `make docker-build` / `make docker-run` ;
  publication GHCR sur `main` (tags `latest` + sha).
- **Où c'est implémenté** : `Dockerfile`, `.dockerignore`,
  `.github/workflows/ci-cd.yml · docker-package`.

### D2 — Workflows GitHub Actions
- **À quoi ça sert** : CI (tests → pipeline → gate → artefacts → CML →
  Docker → GHCR) sur push/PR/manuel, CD (monitoring quotidien + relance).
- **Où c'est implémenté** : `.github/workflows/ci-cd.yml`,
  `.github/workflows/cd-monitor.yml`.

### D3 — Tests unitaires (pytest, 24 tests)
- **À quoi ça sert** : verrouiller le comportement — données (colonnes,
  déséquilibre, effet du drift, clipping), modèle (seuil, baseline,
  importance, PSI/drift), API (health, prédictions valides, refus 400).
- **Comment l'utiliser** : `pytest tests/ -q` ou `make test`.
- **Où c'est implémenté** : `tests/test_data.py`, `tests/test_model.py`.

### D4 — Tableau de bord de supervision (Next.js)
- **À quoi ça sert** : démonstration visuelle de bout en bout — métriques,
  matrice de confusion, figures CML, prédiction live, simulation, drift,
  ré-entraînement — en s'appuyant sur l'API Flask via un proxy serveur.
- **Où c'est implémenté** (à la racine du projet, hors `mlops-fraud-detection/`) :
  `src/app/page.tsx` (5 onglets), `src/components/dashboard/*.tsx`
  (`overview-tab`, `metrics-tab`, `pipeline-tab`, `predict-tab`,
  `drift-tab`, `shared`), routes `src/app/api/`
  (`metrics`, `report`, `workflow`, `figure/[name]`, `flask/[...path]` —
  proxy vers le mini-service Flask port 5000).

### D5 — Configuration centralisée
- **À quoi ça sert** : ajuster tailles de données, taux de fraude, split,
  hyperparamètres, grille de seuil, baseline, seuils de drift, chemin de la
  base — **sans toucher au code**.
- **Où c'est implémenté** : `config/config.yaml`, chargé partout via
  `src/utils/helpers.py · load_config()`.

### D6 — Raccourcis Makefile
| Commande | Effet |
|---|---|
| `make pipeline` | pipeline complet (données → modèle → rapport CML) |
| `make app` | démarre l'interface Flask (port 5000) |
| `make test` | tests pytest |
| `make drift` | analyse du drift sur la base Data Live |
| `make performance` | performance sur labels réels |
| `make docker-build` / `make docker-run` | image + conteneur |
| `make clean` | supprime artefacts générés et caches |

---

## Tableau récapitulatif

| ID | Fonctionnalité | Point d'entrée utilisateur | Fichiers principaux |
|---|---|---|---|
| A1 | Formulaire de prédiction | `GET /` | `app/templates/index.html`, `app/__init__.py` |
| A2 | Validation des entrées | erreurs 400 / encadré orange | `app/validation.py` |
| A3 | Verdict + probabilité + seuil | `POST /predict`, `POST /api/predict` | `app/__init__.py` |
| A4 | API JSON | `POST /api/predict` | `app/__init__.py` |
| A5 | Journalisation SQLite | — (transparent) | `app/db.py` |
| A6 | Health check | `GET /health` | `app/__init__.py` |
| B1 | Données synthétiques / Kaggle | `run_pipeline.py` | `src/data/generate_data.py` |
| B2 | Préparation des données | `run_pipeline.py` | `src/data/prepare_data.py` |
| B3 | Entraînement RF / XGBoost | `run_pipeline.py` | `src/models/train.py` |
| B4 | Seuil optimal | `run_pipeline.py` | `src/models/train.py` |
| B5 | Évaluation + figures | `run_pipeline.py` | `src/models/evaluate.py` |
| B6 | Gate de baseline | échec CI | `src/models/validate.py` |
| B7 | Rapport CML | commentaire GitHub | `src/models/report.py`, `ci-cd.yml` |
| B8 | Versioning / registre | `models/registry.json` | `src/utils/helpers.py` |
| C1 | Data Drift PSI/KS/TV | `scripts/check_drift.py` | `src/drift/*` |
| C2 | Performance live | `scripts/monitor_performance.py` | `scripts/`, `app/__init__.py` |
| C3 | Boucle CD (relance) | cron + `POST /api/retrain` | `cd-monitor.yml`, `app/__init__.py` |
| C4 | Rechargement à chaud | — (transparent) | `app/__init__.py · ModelService` |
| C5 | Simulation de trafic | `POST /api/simulate/live` | `app/__init__.py`, `generate_data.py` |
| D1 | Docker | `make docker-*` | `Dockerfile` |
| D2 | CI/CD GitHub Actions | push / PR / cron | `.github/workflows/*` |
| D3 | Tests | `pytest tests/ -q` | `tests/` |
| D4 | Dashboard Next.js | racine du projet | `src/app/page.tsx`, `src/components/dashboard/` |
| D5 | Configuration centralisée | `config/config.yaml` | `src/utils/helpers.py` |
| D6 | Makefile | `make <cible>` | `Makefile` |

---

**Pour aller plus loin** → [04-methodologie-entrainement.md](04-methodologie-entrainement.md)
· [05-dictionnaire-code.md](05-dictionnaire-code.md)
