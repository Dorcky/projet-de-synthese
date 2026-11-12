# 04 — Diagramme de classes

> **Catégorie : conception UML** — représente les classes, leurs attributs,
> leurs méthodes et leurs relations.

## Objectif

Montrer l'organisation objet du projet autour de **trois ensembles** :
l'application Flask (production), le module de drift (maintenance) et le
pipeline ML (entraînement/évaluation). Les classes reflètent fidèlement les
modules Python du dépôt.

## Diagramme

![Diagramme de classes](images/04-classes.png)

```mermaid
classDiagram
    %% ================= APPLICATION FLASK =================
    class ApplicationFlask {
        +create_app() Flask
        +index() HTML
        +html_predict() HTML
        +api_predict() JSON
        +health() JSON
        +api_simulate() JSON
        +api_drift_check() JSON
        +api_retrain() JSON
    }
    class ModelService {
        -_artifact: dict
        -_lock: Lock
        +load() dict
        +predict(features) tuple
        +version: str
    }
    class TransactionValidator {
        +NUMERIC_RULES: dict
        +CATEGORICAL_RULES: dict
        +validate_transaction(data) tuple
    }
    class FraudDatabase {
        +init_db(path)
        +save_prediction(payload, prediction, proba, version)
        +get_stats(path) dict
        +get_labeled_predictions(path) list
        +mark_last_drift_retrain(path)
    }
    class ModelArtifact {
        +model: Classifier
        +preprocessor: ColumnTransformer
        +threshold: float
        +metadata: dict
    }

    %% ================= DRIFT =================
    class DriftMonitor {
        +collect_live_data(db_path) DataFrame
        +run_drift_check(db_path, cfg) dict
    }
    class DriftDetector {
        +compute_psi(expected, actual) float
        +detect_drift(live, reference, cfg) dict
    }

    %% ================= PIPELINE ML =================
    class PipelineRunner {
        +run_pipeline(cfg, seed, fast) int
    }
    class DataGenerator {
        +generate_synthetic_transactions(n, fraud_ratio, drift)
        +load_kaggle_creditcard(csv_path) DataFrame
        +generate_dataset(cfg, seed, drift) DataFrame
    }
    class DataPreparer {
        +clean_dataframe(df) DataFrame
        +build_preprocessor() ColumnTransformer
        +prepare_data(cfg) dict
    }
    class ModelTrainer {
        +build_models(cfg) dict
        +optimize_threshold(y, proba, cfg) float
        +train_models(cfg) tuple
        +select_best_model(results, cfg) dict
    }
    class ModelEvaluator {
        +evaluate_model(model, threshold, X, y) dict
        +plot_confusion_matrix(cm, cfg) str
        +plot_roc_pr_curves(model, X, y, cfg) str
        +build_reference_stats(frame, cfg) dict
    }
    class BaselineValidator {
        +check_baseline(test_metrics, baseline_cfg) dict
    }
    class CMLReporter {
        +build_report_md(metrics, metadata) str
        +generate_report_file(metrics, metadata, cfg) str
    }

    %% ================= RELATIONS =================
    ApplicationFlask --> ModelService : scoring
    ApplicationFlask --> TransactionValidator : contrôle des entrées
    ApplicationFlask --> FraudDatabase : journalisation
    ApplicationFlask --> DriftMonitor : POST /api/drift/check
    ApplicationFlask --> PipelineRunner : POST /api/retrain
    ModelService ..> ModelArtifact : charge (joblib)
    DriftMonitor --> DriftDetector : calcul PSI / KS / TV
    DriftMonitor --> FraudDatabase : lit le Data Live
    PipelineRunner --> DataGenerator : étape 1
    PipelineRunner --> DataPreparer : étape 2
    PipelineRunner --> ModelTrainer : étape 3
    PipelineRunner --> ModelEvaluator : étape 4
    PipelineRunner --> BaselineValidator : étape 5 (gate)
    PipelineRunner --> CMLReporter : étape 6 (report.md)
    ModelEvaluator ..> ModelTrainer : modèle entraîné
```

## Lecture

- **Flèches pleines** = association/utilisation ; **pointillées** =
  dépendance faible (chargement d'artefact, résultat d'entraînement) ;
- `ApplicationFlask` est le **point d'entrée unique** de la production :
  elle orchestre validation → scoring → journalisation, et expose le drift
  et la relance de pipeline ;
- `ModelService` encapsule l'artefact joblib (`ModelArtifact`) avec un
  verrou thread-safe : c'est elle qui permet le **rechargement à chaud**
  après un ré-entraînement ;
- `PipelineRunner` suit l'ordre strict du cahier des charges :
  données → préparation → entraînement → évaluation → **gate** → rapport.

## Correspondance code

| Classe du diagramme | Module réel |
|---|---|
| `ApplicationFlask` | `app/__init__.py · create_app()` |
| `ModelService` | `app/__init__.py · ModelService` |
| `TransactionValidator` | `app/validation.py` |
| `FraudDatabase` | `app/db.py` |
| `DriftMonitor` / `DriftDetector` | `src/drift/monitor.py` / `src/drift/detect_drift.py` |
| `PipelineRunner` | `scripts/run_pipeline.py · run_pipeline()` |
| `DataGenerator` / `DataPreparer` | `src/data/generate_data.py` / `src/data/prepare_data.py` |
| `ModelTrainer` / `ModelEvaluator` | `src/models/train.py` / `src/models/evaluate.py` |
| `BaselineValidator` / `CMLReporter` | `src/models/validate.py` / `src/models/report.py` |
