"""Accès SQLite : stockage des requêtes de production (jeu « Data Live »)."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

SCHEMA = """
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
"""


def get_conn(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=15)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str | Path) -> None:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = get_conn(db_path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def save_prediction(
    db_path: str | Path,
    payload: dict,
    prediction: int,
    fraud_probability: float,
    model_version: str,
    true_label: int | None = None,
) -> int:
    """Enregistre une requête + sa prédiction (et le label réel s'il arrive)."""
    conn = get_conn(db_path)
    try:
        cur = conn.execute(
            "INSERT INTO predictions"
            " (created_at, model_version, payload_json, prediction,"
            "  fraud_probability, true_label)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (
                _now(),
                model_version,
                json.dumps(payload, ensure_ascii=False),
                int(prediction),
                float(fraud_probability),
                None if true_label is None else int(true_label),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def get_stats(db_path: str | Path) -> dict:
    conn = get_conn(db_path)
    try:
        row = conn.execute(
            "SELECT COUNT(*) AS total,"
            " SUM(CASE WHEN prediction = 1 THEN 1 ELSE 0 END) AS fraud,"
            " AVG(fraud_probability) AS avg_proba,"
            " MAX(created_at) AS last_at"
            " FROM predictions"
        ).fetchone()
        return {
            "total": int(row["total"] or 0),
            "fraud_predicted": int(row["fraud"] or 0),
            "fraud_rate": float((row["fraud"] or 0) / row["total"]) if row["total"] else 0.0,
            "avg_fraud_probability": float(row["avg_proba"] or 0.0),
            "last_request_at": row["last_at"],
        }
    finally:
        conn.close()


def get_labeled_predictions(db_path: str | Path) -> list[tuple[int, int]]:
    """Paires (prédiction, label réel) pour le suivi de performance."""
    conn = get_conn(db_path)
    try:
        rows = conn.execute(
            "SELECT prediction, true_label FROM predictions"
            " WHERE true_label IS NOT NULL"
        ).fetchall()
        return [(int(r["prediction"]), int(r["true_label"])) for r in rows]
    finally:
        conn.close()


def mark_last_drift_retrain(db_path: str | Path) -> None:
    conn = get_conn(db_path)
    try:
        conn.execute(
            "UPDATE drift_checks SET retrain_triggered = 1"
            " WHERE id = (SELECT MAX(id) FROM drift_checks)"
        )
        conn.commit()
    finally:
        conn.close()


def _now() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat(timespec="seconds")
