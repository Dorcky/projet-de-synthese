"""Génère une base Data Live simulée (drift) pour le workflow CD.

Idempotent : écrase la base existante.

Signature réelle du générateur :
  generate_synthetic_transactions(n_samples, fraud_ratio, seed, drift, drift_level)

Schéma réel de la table `predictions` :
  (id, created_at, model_version, payload_json, prediction,
   fraud_probability, true_label)
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data.generate_data import generate_synthetic_transactions

DB_PATH = Path("db/fraud_app.db")
N_SAMPLES = 300
SEED = 42


def main() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    # drift=True + drift_level=1.0 → dérive marquée, détectable par PSI/KS
    df = generate_synthetic_transactions(
        n_samples=N_SAMPLES,
        seed=SEED,
        drift=True,
        drift_level=1.0,
    )

    feature_cols = [
        "amount", "hour", "time_since_last_tx", "distance_from_home",
        "ratio_amount_median", "nb_tx_24h", "nb_tx_7d", "account_age_days",
        "avg_amount_30d", "location_risk_score", "merchant_category",
        "transaction_type",
    ]

    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE predictions (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          created_at TEXT NOT NULL,
          model_version TEXT,
          payload_json TEXT NOT NULL,
          prediction INTEGER NOT NULL,
          fraud_probability REAL NOT NULL,
          true_label INTEGER
        )
        """
    )

    label_col = "is_fraud" if "is_fraud" in df.columns else None

    for _, row in df.iterrows():
        payload = {c: row[c] for c in feature_cols if c in row}
        for k, v in list(payload.items()):
            if hasattr(v, "item"):
                payload[k] = v.item()
        true_label = int(row[label_col]) if label_col else None
        conn.execute(
            "INSERT INTO predictions "
            "(created_at, model_version, payload_json, prediction, "
            " fraud_probability, true_label) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                "2026-11-19T00:00:00+00:00",
                "v1.4",
                json.dumps(payload),
                0,
                0.0,
                true_label,
            ),
        )
    conn.commit()
    conn.close()
    print(f"Base Data Live simulee : {DB_PATH} ({len(df)} lignes)")


if __name__ == "__main__":
    main()
