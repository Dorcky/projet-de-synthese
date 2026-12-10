# MLOps Fraud Detection — Pipeline de Détection de Fraude de Bout en Bout

[!\[Python 3.10+\](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/) [!\[DVC\](https://img.shields.io/badge/DVC-Data%20Versioning-945DD6?logo=dvc&logoColor=white)](https://dvc.org/) [!\[MLflow\](https://img.shields.io/badge/MLflow-Tracking%20%26%20Registry-0194E2?logo=mlflow&logoColor=white)](https://mlflow.org/) [!\[Evidently\](https://img.shields.io/badge/Evidently-Drift%20Monitoring-F97316)](https://www.evidentlyai.com/) [!\[Tests\](https://img.shields.io/badge/Pytest-27%20passed-10B981?logo=pytest&logoColor=white)](https://docs.pytest.org/)

**Dépôt GitHub :** [Dorcky/projet-de-synthese](https://github.com/Dorcky/projet-de-synthese)

Application complète de **détection de fraude financière** conçue selon les bonnes pratiques MLOps. Le projet intègre le versionnement des données avec DVC, le suivi des expériences et le registre des modèles avec MLflow, la surveillance de la dérive avec Evidently, une API FastAPI et une suite de tests automatisés.

---

## Table des matières

- Architecture et cycle de vie
- Technologies utilisées
- Structure du dépôt
- Prérequis
- Installation
- Exécution du projet
- Interfaces graphiques
- Exécution des tests
- Bonnes pratiques MLOps
- Auteur

---

## Architecture et cycle de vie

!Architecture MLOps Fraud Detection

### Vue d'ensemble des 5 piliers

| Pilier | Technologies | Fonctionnalités |
| --- | --- | --- |
| Données et versionnement | DVC, NumPy, Pandas | Versionnement, nettoyage, transformation et séparation des données. |
| Entraînement et sélection | RandomForest, XGBoost, skops | Entraînement comparatif, optimisation du seuil de classification et sérialisation des modèles. |
| Tracking et Model Registry | MLflow, SQLite | Suivi des expériences, métriques, artefacts et gestion du modèle champion. |
| Surveillance et Drift | Evidently, PSI, KS, TV | Détection de dérive des données et des prédictions, génération de rapports HTML. |
| API et qualité | FastAPI, Pydantic, Pytest | API de prédiction, validation des entrées et tests automatisés. |

---

## Technologies utilisées

- **Python 3.10+** : langage principal.
- **Pandas / NumPy** : traitement et manipulation des données.
- **Scikit-learn** : entraînement et évaluation des modèles.
- **RandomForest / XGBoost** : algorithmes de classification.
- **DVC** : versionnement des données.
- **MLflow** : tracking des expériences et Model Registry.
- **Evidently** : monitoring et détection de drift.
- **FastAPI** : exposition du modèle via une API REST.
- **Pydantic** : validation des données entrantes.
- **Pytest** : tests unitaires et d'intégration.
- **skops** : sérialisation sécurisée des modèles.

---

## Structure du dépôt

text

```text
projet-de-synthese/
│
├── .dvc/
│   └── config
│
├── mindmap.jpeg

![Architecture MLOps Fraud Detection](./mindmap.jpeg)
├── README.md
│
└── mlops-fraud-detection/
    │
    ├── configs/
    │   └── Configuration du pipeline
    │
    ├── data/
    │   ├── raw.dvc
    │   └── processed.dvc
    │
    ├── reports/
    │   └── evidently_drift_report.html
    │
    ├── src/
    │   ├── api/
    │   │   └── app.py
    │   │
    │   ├── data/
    │   │   └── Préparation des données
    │   │
    │   ├── drift/
    │   │   └── detect_drift.py
    │   │
    │   ├── models/
    │   │   └── train.py
    │   │
    │   └── utils/
    │       └── helpers.py
    │
    ├── tests/
    │   ├── test_data.py
    │   ├── test_model.py
    │   └── test_mlops_integrations.py
    │
    └── requirements.txt
```

---

## Prérequis

Avant de commencer, assurez-vous de disposer des outils suivants :

- Python 3.10 ou supérieur.
- Git.
- pip.
- Environnement virtuel Python (`venv`).
- DVC.

---

## Installation

### 1. Cloner le dépôt GitHub

bash

```bash
git clone https://github.com/Dorcky/projet-de-synthese.git

cd projet-de-synthese
```

### 2. Accéder au projet

bash

```bash
cd mlops-fraud-detection
```

### 3. Créer un environnement virtuel

**Windows PowerShell :**

powershell

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1
```

**Linux / macOS :**

bash

```bash
python3 -m venv .venv

source .venv/bin/activate
```

### 4. Installer les dépendances

bash

```bash
python -m pip install --upgrade pip

pip install -r requirements.txt
```

### 5. Récupérer les données avec DVC

Revenir à la racine du dépôt :

bash

```bash
cd ..
```

Récupérer les données versionnées :

bash

```bash
dvc pull
```

Puis revenir dans le dossier du projet :

bash

```bash
cd mlops-fraud-detection
```

**Remarque :** le stockage distant DVC doit être configuré et accessible pour récupérer les données.

---

## Exécution du projet

### 1. Entraînement des modèles

Le pipeline entraîne et compare les modèles RandomForest et XGBoost, optimise le seuil de classification, enregistre les métriques dans MLflow et sélectionne le meilleur modèle.

bash

```bash
python -c "from src.utils.helpers import load_config; from src.models.train import train_models, select_best_model; cfg = load_config(); _, res = train_models(cfg); print('Champion :', select_best_model(res, cfg))"
```

Le modèle sélectionné est enregistré dans le registre MLflow sous le nom :

`fraud-detection-model`

L'alias du modèle retenu est :

`champion`

### 2. Lancer MLflow UI

Depuis le dossier `mlops-fraud-detection` :

bash

```bash
mlflow ui --backend-store-uri sqlite:///mlflow.db --host 127.0.0.1 --port 5000
```

Accéder à l'interface :

**http://127.0.0.1:5000**

Cette interface permet de :

- Consulter les expériences d'entraînement.
- Comparer les modèles.
- Examiner les métriques de performance.
- Consulter les hyperparamètres.
- Explorer les artefacts.
- Vérifier le registre des modèles et l'alias `champion`.

### 3. Détection de dérive avec Evidently

Le module de détection de drift permet de comparer les distributions des données de référence avec celles des nouvelles données.

Indicateurs utilisés :

- PSI (Population Stability Index).
- KS (Kolmogorov-Smirnov).
- TV (Total Variation).

Exemple d'exécution :

bash

```bash
python -c "import numpy as np, pandas as pd; from src.drift.detect_drift import generate_evidently_report; rng = np.random.default_rng(42); ref = {'numeric': {'amount': {'sample': rng.normal(100, 25, 100).tolist()}}}; live = pd.DataFrame({'amount': rng.normal(140, 40, 100)}); print('Rapport généré :', generate_evidently_report(ref, live))"
```

Le rapport HTML est généré dans :

text

```text
reports/evidently_drift_report.html
```

### 4. Démarrer l'API FastAPI

Exécuter :

bash

```bash
uvicorn src.api.app:app --host 127.0.0.1 --port 8000 --reload
```

Documentation interactive Swagger :

**http://127.0.0.1:8000/docs**

Endpoints disponibles :

| Méthode | Endpoint | Description |
| --- | --- | --- |
| GET | `/health` | Vérification de l'état de l'API. |
| POST | `/predict` | Prédiction de fraude financière. |

Exemple de vérification :

bash

```bash
curl http://127.0.0.1:8000/health
```

Exemple de prédiction :

bash

```bash
curl -X POST http://127.0.0.1:8000/predict \
-H "Content-Type: application/json" \
-d '{"amount": 245.50, "age": 34}'
```

**Important :** adaptez les champs JSON au schéma Pydantic réellement défini dans `src/api/`.

---

## Interfaces graphiques

Le projet dispose de deux interfaces principales pour visualiser et tester son fonctionnement.

### 1. MLflow UI — Suivi des expériences et des modèles

!MLflow

URL :

http://127.0.0.1:5000

Cette interface permet de visualiser les expériences, les métriques, les artefacts et le modèle champion.

### 2. FastAPI Swagger — Interface interactive de prédiction

URL :

http://127.0.0.1:8000/docs

Cette interface permet de tester directement les endpoints de l'API, notamment `/health` et `/predict`.

### 3. Rapport de monitoring Evidently

Fichier :

text

```text
mlops-fraud-detection/reports/evidently_drift_report.html
```

Ouvrir ce fichier dans un navigateur pour consulter le rapport de détection de dérive.

---

## Exécution des tests

La suite de tests utilise Pytest pour vérifier :

- La qualité et l'intégrité des données.
- Le fonctionnement des modèles.
- Les seuils de classification.
- Les endpoints de l'API.
- Les intégrations MLflow.
- La génération des rapports Evidently.

Lancer les tests :

bash

```bash
pytest -v
```

Résultat attendu, si l'environnement et les données de test sont correctement configurés :

text

```text
27 passed
```

---

## Bonnes pratiques MLOps

### Sécurité

Utilisation de `skops` pour la sérialisation et le chargement des modèles avec contrôle des types autorisés.

### Reproductibilité

- Code source versionné avec Git.
- Données versionnées avec DVC.
- Entraînements suivis avec MLflow.
- Configuration centralisée.
- Tests automatisés avec Pytest.

### Monitoring

Surveillance de la dérive des données et des prédictions avec Evidently et des indicateurs statistiques.

### Industrialisation

Exposition du modèle via une API REST FastAPI avec validation des entrées et documentation Swagger.

---

## Auteur

**Dorcky**

GitHub : https://github.com/Dorcky

Dépôt du projet : <https://github.com/Dorcky/projet-de-synthese>

---

## Licence

Projet réalisé dans le cadre d'un projet de synthèse autour du Machine Learning et des pratiques MLOps.

---

**MLOps Fraud Detection — From Data to Deployment.**

## Dernière étape : publier sur GitHub

Dans PowerShell, exécutez :

powershell

```powershell
$repoRoot = "F:\projet-de-synthese"

Set-Location $repoRoot

git add README.md mindmap.jpeg

git status

git commit -m "Add complete MLOps project documentation"

git push origin main
```

## Test d'affichage du Mindmap

<img src="./mindmap.jpeg" alt="Mindmap architecture MLOps" width="900" />

![Mindmap GitHub Raw](https://raw.githubusercontent.com/Dorcky/projet-de-synthese/main/mindmap.jpeg)
