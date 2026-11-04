#!/usr/bin/env python3
"""Suivi périodique des performances en production (phase CD).

Calcule rappel / précision / F1 sur les requêtes pour lesquelles le label
réel (`true_label`) est désormais disponible, compare le rappel observé à la
baseline et signale une dégradation (code 2) pour déclencher un nouveau
cycle d'entraînement.
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sklearn.metrics import (  # noqa: E402
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

from src.utils.helpers import load_config, p, save_json, utc_now_iso  # noqa: E402


def monitor_performance(cfg: dict) -> dict:
    db_path = p(cfg["app"]["db_path"])
    conn = sqlite3.connect(str(db_path))
    try:
        rows = conn.execute(
            "SELECT prediction, true_label FROM predictions "
            "WHERE true_label IS NOT NULL"
        ).fetchall()
    finally:
        conn.close()

    if not rows:
        result = {
            "n_labeled": 0,
            "message": "Aucun label réel disponible pour le moment.",
            "created_at": utc_now_iso(),
        }
        save_json(result, p("reports", "performance_latest.json"))
        return result

    y_pred = [r[0] for r in rows]
    y_true = [r[1] for r in rows]
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    result = {
        "n_labeled": len(rows),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "created_at": utc_now_iso(),
    }

    baseline_recall = float(cfg["baseline"]["recall_min"])
    degraded = result["recall"] < baseline_recall * 0.9  # tolérance de 10 %
    result["baseline_recall"] = baseline_recall
    result["degraded"] = degraded
    result["message"] = (
        f"Rappel live {result['recall']:.3f} < "
        f"{baseline_recall * 0.9:.3f} — dégradation détectée, "
        "ré-entraînement recommandé."
        if degraded
        else f"Rappel live {result['recall']:.3f} — performances conformes."
    )
    save_json(result, p("reports", "performance_latest.json"))
    return result


def main() -> int:
    cfg = load_config()
    result = monitor_performance(cfg)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 2 if result.get("degraded") else 0


if __name__ == "__main__":
    sys.exit(main())
