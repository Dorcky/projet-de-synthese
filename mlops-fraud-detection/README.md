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

## 📖 Documentation détaillée (`doc/`)

| Document | Contenu |
|---|---|
| [`doc/01-presentation-projet.md`](doc/01-presentation-projet.md) | Le projet, son architecture et son cycle de vie MLOps de bout en bout |
| [`doc/02-interface-utilisateur.md`](doc/02-interface-utilisateur.md) | Mode d'emploi des interfaces (Flask + dashboard), exemples `curl` |
| [`doc/03-fonctionnalites.md`](doc/03-fonctionnalites.md) | Catalogue des fonctionnalités de l'application et leur utilisation |
| [`doc/04-methodologie-entrainement.md`](doc/04-methodologie-entrainement.md) | Méthodologie ML : déséquilibre, seuil optimal, baseline, ré-entraînement |
| [`doc/05-dictionnaire-code.md`](doc/05-dictionnaire-code.md) | **Dictionnaire fonctionnalités → fichiers** (où est implémentée chaque fonctionnalité) |
| [`doc/diagrammes/`](doc/diagrammes/README.md) | **14 diagrammes** (UML, BPMN, BDD, UI/UX) — images PNG + sources Mermaid éditables |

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
├── doc/                        # Documentation détaillée (cf. tableau ci-dessus)
│   └── diagrammes/             # 14 diagrammes (PNG + sources Mermaid)
├── Dockerfile                  # Image modèle + Flask (utilisateur non root)
└── Makefile                    # pipeline / app / test / drift / docker
```

## 4. Démarrer l'application pas à pas (sans souci)

### Prérequis

- **Python 3.11+** et `pip` ; `git` ; optionnel : `make`, `docker`.
- ~2 Go de RAM et ~200 Mo d'espace disque (pipeline complet : ~1–2 min).

### Étape 1 — Environnement virtuel + dépendances

```bash
git clone <votre-depot> && cd mlops-fraud-detection
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

### Étape 2 — Entraîner le modèle (pipeline complet, une seule commande)

```bash
python scripts/run_pipeline.py
# Variantes : make pipeline  ·  python scripts/run_pipeline.py --fast (jeu réduit)
```

Le script enchaîne **génération des données → préparation → entraînement
RF & XGBoost → seuil optimal → évaluation sur test → gate de baseline →
rapport CML + figures**. À la fin vous devez voir :

- `Baseline atteinte : True` (sinon le pipeline échoue volontairement) ;
- les artefacts : `models/model_final.joblib`, `models/metadata.json`,
  `reports/report.md`, `reports/metrics.json`, `reports/figures/*.png`.

> ⚠️ **Le modèle doit être entraîné avant de démarrer l'interface** —
> sans `models/model_final.joblib`, l'app démarre mais refuse les
> prédictions (503).

### Étape 3 — Lancer l'interface Flask

```bash
python app/flask_app.py            # ou : make app
 * Running on http://0.0.0.0:5000
```

Ouvrez ensuite `http://localhost:5000` : remplissez le formulaire (12
champs, valeurs d'exemple pré-remplies) et cliquez sur **« Analyser la
transaction »** — verdict **Légitime / Frauduleuse**, probabilité de fraude
et seuil appliqué. Chaque prédiction est enregistrée dans `db/fraud_app.db`.

Vérification rapide de l'API :

```bash
curl http://localhost:5000/health      # {"status":"ok","model_loaded":true,...}
```

### Étape 4 — (optionnel) Tester la boucle MLOps complète

```bash
# Injecter du trafic de production simulé (300 transactions)
curl -X POST http://localhost:5000/api/simulate/live \
  -H "Content-Type: application/json" -d '{"n":300}'

# Puis du trafic DÉRIVÉ, et constater la détection de drift
curl -X POST http://localhost:5000/api/simulate/live \
  -H "Content-Type: application/json" -d '{"n":300,"drift":true}'
python scripts/check_drift.py          # code 2 = dérive détectée

# Relancer une itération d'entraînement (boucle CD)
curl -X POST http://localhost:5000/api/retrain
```

### Étape 5 — Tests et surveillance

```bash
pytest tests/ -q                       # 24 tests unitaires (ou : make test)
python scripts/check_drift.py          # drift (PSI/KS/TV)
python scripts/monitor_performance.py  # performance sur labels réels
```

### Variables d'environnement

| Variable | Défaut | Rôle |
|---|---|---|
| `PORT` | `5000` | Port d'écoute de l'interface Flask |
| `FRAUD_DB_PATH` | `db/fraud_app.db` | Chemin de la base SQLite « Data Live » (Docker : `/data/fraud_app.db`) |

### Docker

```bash
docker build -t fraud-detector:latest .
docker run --rm -p 5000:5000 -v fraud-db:/data fraud-detector:latest
curl http://localhost:5000/health
```

L'image n'est publiée (GHCR) que si le job CI `train-evaluate` réussit :
**aucun modèle sous la baseline n'est empaqueté ni déployé.**

### Dépannage (FAQ)

| Symptôme | Cause probable | Solution |
|---|---|---|
| `« Modèle non chargé »` / 503 sur `/api/predict` | Pipeline jamais exécuté | `python scripts/run_pipeline.py` |
| Le pipeline échoue avec `Baseline non atteinte` | Modèle sous les seuils (recall/F1/précision) | Comportement normal du gate : relancez (autre `--seed`) ou ajustez `config/config.yaml` |
| `Address already in use` au démarrage | Port 5000 occupé | `PORT=5001 python app/flask_app.py` |
| `ModuleNotFoundError: src` | Commande lancée hors de la racine du dépôt | Se placer à la racine (le `venv` activé) |
| Prédictions refusées 400 | Champ hors bornes / catégorie inconnue | Messages d'erreur détaillés dans la réponse (`details`) |
| Drift « Statistiques de référence absentes » | `models/reference_stats.json` manquant | Relancer le pipeline |
| Base « Data Live » perdue en Docker | Volume non monté | Lancer avec `-v fraud-db:/data` |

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
