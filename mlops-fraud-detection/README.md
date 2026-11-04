# 🛡️ Prédicteur de Fraude sur Cartes Bancaires

**Classification & Monitoring — Projet MLOps**

Pipeline complet de Machine Learning pour la détection de fraude sur les
transactions par carte bancaire : préparation des données, entraînement,
évaluation automatisée, validation par baseline, packaging Docker, interface
Flask, stockage des requêtes, détection du **Data Drift** et relance
automatique d'un nouveau cycle de déploiement continu (CD).

[![CI/CD](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white)](.github/workflows/ci-cd.yml)
[![CML](https://img.shields.io/badge/Rapport-CML-4C8C4A)](reports/report.md)
[![Docker](https://img.shields.io/badge/Docker-packag%C3%A9-2496ED?logo=docker&logoColor=white)](Dockerfile)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](requirements.txt)

---

## 1. Le défi technique : le déséquilibre des classes

Les transactions frauduleuses représentent **~0.7 %** du total. L'exactitude
globale (accuracy) est donc trompeuse : un modèle prédisant « légitime »
partout atteindrait 99.3 % d'accuracy sans détecter une seule fraude.

Le projet privilégie donc :

| Métrique | Rôle | Baseline |
|---|---|---|
| **Rappel** (classe fraude) | Prioritaire — les faux négatifs sont les fraudes non détectées | ≥ 0.85 |
| **F1-score** (classe fraude) | Équilibre rappel / précision | ≥ 0.80 |
| **Précision** (classe fraude) | Limiter les transactions légitimes bloquées | ≥ 0.55 |
| **Matrice de confusion** | Analyse des FN / FP | — |

Le déséquilibre est traité par **pondération des classes**
(`class_weight="balanced"` pour Random Forest, `scale_pos_weight` pour
XGBoost) et par une **recherche de seuil de décision optimal** : le seuil
maximise le F1 sous contrainte de rappel ≥ 0.85 sur le jeu de validation.

## 2. Architecture générale

```
                    ┌──────────────────────────────────────────────┐
                    │              PIPELINE CI (GitHub Actions)    │
                    │                                              │
  Données ──────────►  génération / Kaggle ──► préparation         │
  (synthétiques        (make_classification,   (nettoyage, split   │
  déséquilibrées)       déséquilibre ~0.7 %)    stratifié 70/15/15) │
                              │                                    │
                              ▼                                    │
                       entraînement (RF / XGBoost,                 │
                       poids de classes + seuil optimal)           │
                              │                                    │
                              ▼                                    │
                       évaluation sur test isolé                   │
                       (recall, precision, F1,                     │
                        matrice de confusion, AUC)                 │
                              │                                    │
                              ▼                                    │
                    ┌─ baseline atteinte ? ─┐                      │
                    │ NON                   │ OUI                  │
                    ▼                       ▼                      │
               pipeline échoué        rapport CML (report.md)      │
               (pas de déploiement)   matrice + importance vars    │
                                          │                        │
                                          ▼                        │
                              packaging Docker (modèle + Flask)    │
                              smoke test /health                   │
                    └──────────────────┬───────────────────────────┘
                                       ▼
                    ┌──────────────────────────────────────────────┐
                    │            PRODUCTION (phase CD)             │
                    │                                              │
                    │  Interface Flask : formulaire + /api/predict │
                    │         │                                    │
                    │         ▼                                    │
                    │  SQLite « Data Live » : requêtes,            │
                    │  prédictions, scores, labels réels           │
                    │         │                                    │
                    │         ▼                                    │
                    │  Monitoring périodique :                     │
                    │   • Data Drift (PSI, KS, TV)                 │
                    │   • Performance sur labels réels             │
                    │         │                                    │
                    │    drift / dégradation ?                     │
                    │         └────► relance du pipeline CI ───────┘
                    └──────────────────────────────────────────────┘
```

## 3. Structure du dépôt

```
.
├── config/config.yaml          # Paramètres (données, modèles, baseline, drift)
├── src/
│   ├── data/
│   │   ├── generate_data.py    # Données synthétiques déséquilibrées (+ Kaggle)
│   │   └── prepare_data.py     # Nettoyage, split stratifié, encodage
│   ├── models/
│   │   ├── train.py            # RF + XGBoost, seuil optimal
│   │   ├── evaluate.py         # Métriques, figures, stats de référence
│   │   ├── validate.py         # Gate de baseline (échoue si non atteinte)
│   │   └── report.py           # Rapport CML report.md
│   └── drift/
│       ├── detect_drift.py     # PSI, KS, TV, dérive des prédictions
│       └── monitor.py          # Collecte live + archivage des checks
├── scripts/
│   ├── run_pipeline.py         # Pipeline de bout en bout (CLI)
│   ├── check_drift.py          # Surveillance drift (code 2 si dérive)
│   └── monitor_performance.py  # Suivi performance sur labels réels
├── app/
│   ├── flask_app.py            # Point d'entrée (python / gunicorn)
│   ├── __init__.py             # Factory : UI HTML + API JSON + boucle CD
│   ├── validation.py           # Validation des entrées utilisateur
│   ├── db.py                   # SQLite « Data Live »
│   └── templates/index.html    # Formulaire de transaction
├── .github/workflows/
│   ├── ci-cd.yml               # CI : pipeline + CML + Docker (si validé)
│   └── cd-monitor.yml          # CD : drift check cron + relance auto
├── tests/                      # Tests unitaires (pytest)
├── models/                     # Artefacts : model_final.joblib, metadata...
├── reports/                    # report.md, metrics.json, figures/
├── Dockerfile                  # Image modèle + Flask (utilisateur non root)
└── Makefile                    # pipeline / app / test / drift / docker
```

## 4. Démarrage rapide

```bash
# 1. Environnement
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Pipeline complet (données → entraînement → rapport CML)
python scripts/run_pipeline.py
# Variante : make pipeline  ·  --fast pour un petit jeu de données

# 3. Interface Flask (formulaire + API de prédiction)
python app/flask_app.py           # http://localhost:5000
# Variante : make app

# 4. Tests
pytest tests/ -q

# 5. Surveillance (après quelques prédictions)
python scripts/check_drift.py         # drift (PSI/KS/TV)
python scripts/monitor_performance.py # performance sur labels réels
```

### Docker

```bash
docker build -t fraud-detector:latest .
docker run --rm -p 5000:5000 -v fraud-db:/data fraud-detector:latest
curl http://localhost:5000/health
```

L'image n'est publiée (GHCR) que si le job CI `train-evaluate` réussit :
**aucun modèle sous la baseline n'est empaqueté ni déployé.**

## 5. Source des données

Deux options (cf. `config/config.yaml` → `data.kaggle_csv`) :

1. **Génération synthétique** (par défaut) : `src/data/generate_data.py`
   simule des variables comportementales conditionnées à la classe
   (montant, heure, distance du domicile, ratio au montant habituel,
   rafales de transactions, ancienneté du compte, score de risque,
   catégorie marchand, canal de paiement) avec un recouvrement partiel
   des classes. Le mode `drift=True` simule la dérive de production.
2. **Jeu public Kaggle** « Credit Card Fraud Detection » : renseigner
   `kaggle_csv: chemin/vers/creditcard.csv` pour l'utiliser.

## 6. Interface Flask

| Route | Description |
|---|---|
| `GET /` | Formulaire de saisie d'une transaction |
| `POST /predict` | Prédiction + affichage (Légitime / Frauduleuse + probabilité) |
| `POST /api/predict` | API JSON — validation stricte des entrées (400 si invalide) |
| `GET /health` | État du service (smoke test Docker) |
| `POST /api/simulate/live` | Injection de trafic de production simulé |
| `GET /api/live/stats` | Statistiques des requêtes stockées |
| `GET /api/live/performance` | Rappel/précision/F1 sur labels réels disponibles |
| `POST /api/drift/check` | Analyse de drift des requêtes live |
| `POST /api/retrain` | Relance d'une itération du pipeline (boucle CD) |

Chaque prédiction est **enregistrée en SQLite** (payload, score de
probabilité, version du modèle) pour constituer le jeu « Data Live ».

## 7. Détection du Data Drift

| Contrôle | Variable numérique | Variable catégorielle |
|---|---|---|
| Méthode | PSI (quantiles d'entraînement) + test KS | Distance totale de variation |
| Stable | PSI < 0.10 | TV < 0.10 |
| Alerte | 0.10 ≤ PSI < 0.20 | 0.10 ≤ TV < 0.20 |
| Dérive | PSI ≥ 0.20 | TV ≥ 0.20 |

Une alerte globale (et une relance du pipeline) est déclenchée si
**≥ 2 variables sont en dérive** ou si le **taux de fraude prédit** varie
de plus de 50 % par rapport à la référence d'entraînement.

## 8. CI/CD (GitHub Actions + CML)

- **`ci-cd.yml`** — push / PR / manuel :
  tests → pipeline complet → **gate de baseline** → artefacts → rapport CML
  publié en commentaire (matrice de confusion, importance des variables,
  courbes ROC/PR) → construction Docker + smoke test → publication GHCR.
- **`cd-monitor.yml`** — cron quotidien :
  analyse du drift sur la base Data Live → si dérive (code 2) :
  `gh workflow run ci-cd.yml` (nouveau cycle) + alerte CML.

## 9. Critères de réussite

- [x] Pipeline de bout en bout sans intervention manuelle (`scripts/run_pipeline.py`)
- [x] Entraînement et évaluation sur un jeu de test reproductible (seed fixe, stratifié)
- [x] Métriques comparées automatiquement à la baseline (`src/models/validate.py`)
- [x] Rapport CML avec matrice de confusion et importance des variables (`reports/report.md`)
- [x] Packaging Docker conditionné à la validation (`needs: train-evaluate`)
- [x] Interface Flask retournant une prédiction exploitable (UI + API)
- [x] Requêtes de production enregistrées en base locale (SQLite)
- [x] Drift détecté et capable de déclencher une nouvelle itération (code 2 → workflow_dispatch)

## 10. Technologies

Python · scikit-learn · XGBoost · Joblib · Flask · Gunicorn · SQLite ·
Docker · GitHub Actions · CML · pytest · matplotlib

---

*Dashboard de démonstration (métriques, prédiction live, simulation de
drift et boucle CD) disponible sur la racine de l'application Next.js
accompagnant ce dépôt.*
