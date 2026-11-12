"""Validation du modèle contre la baseline de performance.

Le modèle n'est empaqueté dans Docker et déployé QUE s'il dépasse les
seuils définis à l'avance (section 6 du cahier des charges) :
- rappel ≥ 0.85 sur la classe frauduleuse ;
- F1-score (fraude) > 0.80 ;
- précision ≥ 0.55 (limiter les fausses alertes sans sacrifier le rappel).
"""
from __future__ import annotations

import sys

from src.utils.helpers import load_json, p


def check_baseline(test_metrics: dict, baseline_cfg: dict) -> dict:
    """Compare les métriques de test aux seuils de la baseline."""
    checks = [
        {
            "metric": "Rappel (classe fraude)",
            "value": test_metrics["recall_fraud"],
            "threshold": float(baseline_cfg["recall_min"]),
            "comparison": ">=",
            "passed": test_metrics["recall_fraud"] >= float(baseline_cfg["recall_min"]),
        },
        {
            "metric": "F1-score (classe fraude)",
            "value": test_metrics["f1_fraud"],
            "threshold": float(baseline_cfg["f1_min"]),
            "comparison": ">=",
            "passed": test_metrics["f1_fraud"] >= float(baseline_cfg["f1_min"]),
        },
        {
            "metric": "Précision (classe fraude)",
            "value": test_metrics["precision_fraud"],
            "threshold": float(baseline_cfg["precision_min"]),
            "comparison": ">=",
            "passed": test_metrics["precision_fraud"] >= float(baseline_cfg["precision_min"]),
        },
    ]
    return {
        "recall_min": float(baseline_cfg["recall_min"]),
        "f1_min": float(baseline_cfg["f1_min"]),
        "precision_min": float(baseline_cfg["precision_min"]),
        "checks": checks,
        "passed": all(c["passed"] for c in checks),
    }


def main() -> int:
    """Point d'entrée CI : lit metrics.json et échoue si la baseline n'est pas atteinte."""
    metrics = load_json(p("reports", "metrics.json"))
    passed = metrics.get("baseline", {}).get("passed", False)
    if passed:
        print("[validate] Baseline ATTEINTE — modèle validé pour le déploiement.")
        return 0
    print("[validate] Baseline NON ATTEINTE — déploiement bloqué.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
