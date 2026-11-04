# 05 — Diagrammes de séquence

> **Catégorie : conception UML** — montrent les échanges entre les
> composants dans l'ordre chronologique.

## Objectif

Documenter les **deux scénarios d'interaction** les plus importants :

1. **Prédiction d'une transaction** (chemin nominal + cas d'erreur) ;
2. **Boucle CD** : détection de dérive → ré-entraînement → rechargement
   du modèle sans redémarrage.

## Scénario 1 — Prédiction d'une transaction

![Séquence prédiction](images/05a-sequence-prediction.png)

```mermaid
sequenceDiagram
    autonumber
    actor Op as Opérateur
    participant UI as Interface Flask<br>(formulaire /api)
    participant V as TransactionValidator
    participant MS as ModelService
    participant MP as Préprocesseur<br>(joblib)
    participant ML as Modèle RF/XGBoost<br>(joblib)
    participant DB as SQLite<br>(Data Live)

    Op->>UI: saisie de la transaction (12 champs)
    UI->>V: validate_transaction(data)
    V-->>UI: (clean, errors)

    alt Entrées invalides
        UI-->>Op: HTTP 400 + liste des erreurs en clair
    else Entrées valides
        UI->>MS: predict(clean)
        MS->>MP: transform(features)
        MP-->>MS: X encodé (22 colonnes)
        MS->>ML: predict_proba(X)
        ML-->>MS: probabilité de fraude p
        MS-->>UI: (prediction, p, seuil)
        UI->>DB: save_prediction(payload, verdict, p, version)
        DB-->>UI: id de la ligne
        UI-->>Op: verdict Légitime / Frauduleuse<br>+ probabilité % + seuil
    end

    note over DB: Chaque prédiction alimente le jeu « Data Live »
```

## Scénario 2 — Dérive détectée → ré-entraînement (boucle CD)

![Séquence ré-entraînement](images/05b-sequence-retrain.png)

```mermaid
sequenceDiagram
    autonumber
    actor Cron as Monitoring CD<br>(cron quotidien)
    participant F as Flask<br>/api/drift/check
    participant DM as DriftMonitor
    participant DD as DriftDetector
    participant REF as reference_stats.json<br>(référence train)
    participant DB as SQLite<br>(Data Live)
    participant PL as run_pipeline.py
    participant MS as ModelService

    Cron->>F: analyse de drift
    F->>DM: run_drift_check(db, cfg)
    DM->>DB: collect_live_data()
    DB-->>DM: requêtes live (features + prédictions)
    DM->>REF: quantiles / histogrammes de référence
    DM->>DD: detect_drift(live, reference, cfg)
    DD-->>DM: statut par variable + verdict global
    DM->>DB: archivage (table drift_checks)
    DM-->>F: rapport de drift

    alt Dérive détectée (≥ 2 variables ou taux de fraude prédit dévié)
        F->>PL: subprocess run_pipeline.py --seed N+1
        PL-->>F: nouveau modèle validé (baseline OK)
        F->>MS: load() — rechargement à chaud
        F->>DB: mark_last_drift_retrain()
        note over F,MS: La nouvelle version sert les requêtes suivantes<br>sans redémarrage de l'application
    else Pas de dérive
        F-->>Cron: statut stable (code 0)
    end
```

## Lecture

- Les blocs `alt/else` représentent les **alternatives** : rejet 400 vs
  prédiction (scénario 1), dérive vs stabilité (scénario 2) ;
- les numéros automatiques facilitent la référence pas à pas dans les
  revues de code ;
- point d'attention : le **préprocesseur et le modèle sont chargés une
  seule fois** (joblib) puis réutilisés — le rechargement n'a lieu
  qu'après un ré-entraînement réussi.

## Correspondance code

| Message | Implémentation |
|---|---|
| `validate_transaction(data)` | `app/validation.py` |
| `predict(clean)` | `app/__init__.py · ModelService.predict()` |
| `save_prediction(...)` | `app/db.py` |
| `run_drift_check(db, cfg)` | `src/drift/monitor.py` |
| `detect_drift(live, reference, cfg)` | `src/drift/detect_drift.py` |
| `subprocess run_pipeline.py --seed` | `app/__init__.py · api_retrain()` |
| `load()` rechargement à chaud | `app/__init__.py · ModelService.load()` |
