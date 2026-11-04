# 11 — Diagramme relationnel (MLD)

> **Catégorie : conception de base de données** — représente les **tables**,
> les **clés primaires** et les **clés étrangères** (modèle logique de
> données = schéma réel de la base SQLite).

## Objectif

Documenter le **schéma physique** réellement créé par `app/db.py`
(constante `SCHEMA`) dans `db/fraud_app.db` : deux tables — `predictions`
(jeu « Data Live ») et `drift_checks` (archivage des analyses de dérive).

## Diagramme

![MLD relationnel](images/11-mld-relationnel.png)

```mermaid
erDiagram
    predictions {
        INTEGER id PK "AUTOINCREMENT"
        TEXT created_at "NOT NULL — horodatage UTC"
        TEXT model_version "ex. v1.3 (réf. metadata.json)"
        TEXT payload_json "NOT NULL — les 12 variables de la transaction"
        INTEGER prediction "NOT NULL — 0 légitime / 1 fraude"
        REAL fraud_probability "NOT NULL — probabilité de fraude"
        INTEGER true_label "NULLABLE — 0/1 quand le label réel arrive"
    }
    drift_checks {
        INTEGER id PK "AUTOINCREMENT"
        TEXT created_at "NOT NULL — horodatage de l'analyse"
        INTEGER n_samples "nb de requêtes live analysées"
        INTEGER drifted "1 si dérive détectée, sinon 0"
        INTEGER retrain_triggered "DEFAULT 0 — marqué par /api/retrain"
        TEXT details_json "rapport PSI/KS/TV complet par variable"
    }

    predictions }o--|| model_versions : "model_version (référence logique)"
    drift_checks }o--o| predictions : "porte sur le lot analysé"
```

## Détail du schéma SQL (extrait de `app/db.py`)

```sql
CREATE TABLE IF NOT EXISTS predictions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at TEXT NOT NULL,
  model_version TEXT,
  payload_json TEXT NOT NULL,
  prediction INTEGER NOT NULL,
  fraud_probability REAL NOT NULL,
  true_label INTEGER
);
CREATE INDEX IF NOT EXISTS idx_predictions_created ON predictions (created_at);

CREATE TABLE IF NOT EXISTS drift_checks (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at TEXT NOT NULL,
  n_samples INTEGER,
  drifted INTEGER,
  retrain_triggered INTEGER DEFAULT 0,
  details_json TEXT
);
```

## Lecture

- **Clés primaires** : `id` (auto-incrément) sur chaque table ;
- **Clé étrangère « logique »** : `predictions.model_version` référence la
  version documentée dans `models/metadata.json` / `registry.json` — SQLite
  ne stocke qu'un `TEXT` (pas de contrainte FK, choix de simplicité
  documenté) ;
- `payload_json` **dénormalise** les 12 variables d'entrée : chaque requête
  est autoportante, ce qui permet au drift d'être recalculé a posteriori
  sans jointure ;
- `predictions.true_label` est **nullable** par conception (cf. MCD, doc 10)
  : rempli lorsque le label réel arrive — `get_labeled_predictions()`
  n'exploite que les lignes renseignées ;
- l'**index** `idx_predictions_created` accélère les sélections par
  fenêtre temporelle (fenêtres d'analyse du drift).

## Cycle de vie des lignes

| Table | Écrite par | Lue par |
|---|---|---|
| `predictions` | `save_prediction()` (UI, API, simulation) | `get_stats()`, `collect_live_data()`, `get_labeled_predictions()`, dashboard |
| `drift_checks` | `run_drift_check()` via `monitor.py` | `mark_last_drift_retrain()`, alertes CML, dashboard |
