"""Surveillance du drift réutilisable (script CLI **et** API Flask).

Collecte les requêtes de production stockées en SQLite, exécute la
détection de drift et archive le résultat (table `drift_checks` +
`reports/drift_report.json`).
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd

from src.drift.detect_drift import detect_drift
from src.utils.helpers import load_json, p, save_json, utc_now_iso


def collect_live_data(db_path: Path, limit: int | None = None):
    """Récupère les requêtes stockées par l'application Flask."""
    if not Path(db_path).exists():
        return None, None
    conn = sqlite3.connect(str(db_path))
    query = "SELECT payload_json, prediction FROM predictions ORDER BY id"
    if limit:
        query += f" DESC LIMIT {int(limit)}"
    try:
        df = pd.read_sql_query(query, conn)
    finally:
        conn.close()
    if df.empty:
        return None, None
    payloads = [json.loads(row) for row in df["payload_json"]]
    return pd.DataFrame(payloads), df["prediction"].to_numpy()


def run_drift_check(db_path: Path, cfg: dict, limit: int | None = None) -> dict:
    """Exécute un cycle complet de vérification de drift et l'archive."""
    db_path = Path(db_path)
    reference = load_json(p(cfg["paths"]["models_dir"], "reference_stats.json"))
    live_df, predictions = collect_live_data(db_path, limit=limit)

    min_samples = int(cfg["drift"]["min_live_samples"])
    if live_df is None or len(live_df) < min_samples:
        report = {
            "n_samples": 0 if live_df is None else int(len(live_df)),
            "drifted": False,
            "retrain_recommended": False,
            "features": [],
            "prediction": {},
            "reasons": [],
            "message": (
                f"Données live insuffisantes "
                f"({0 if live_df is None else len(live_df)} / {min_samples} requêtes)."
            ),
            "created_at": utc_now_iso(),
        }
    else:
        report = detect_drift(reference, live_df, predictions, cfg["drift"])
        report["created_at"] = utc_now_iso()
        report["message"] = (
            "Dérive détectée — nouvelle itération du pipeline recommandée."
            if report["drifted"]
            else "Aucune dérive significative détectée."
        )

    # Traçabilité : table drift_checks + rapport JSON
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS drift_checks ("
            " id INTEGER PRIMARY KEY AUTOINCREMENT,"
            " created_at TEXT NOT NULL,"
            " n_samples INTEGER,"
            " drifted INTEGER,"
            " retrain_triggered INTEGER DEFAULT 0,"
            " details_json TEXT)"
        )
        conn.execute(
            "INSERT INTO drift_checks (created_at, n_samples, drifted, details_json)"
            " VALUES (?, ?, ?, ?)",
            (
                report["created_at"],
                report.get("n_samples", 0),
                1 if report["drifted"] else 0,
                json.dumps(report, ensure_ascii=False),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    save_json(report, p(cfg["paths"]["reports_dir"], "drift_report.json"))
    return report
