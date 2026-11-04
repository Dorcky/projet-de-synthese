#!/usr/bin/env python3
"""CLI de surveillance du Data Drift (voir src/drift/monitor.py).

Retourne le code 2 si une dérive significative est détectée — ce code est
utilisé par le workflow GitHub Actions `cd-monitor.yml` pour déclencher un
nouveau cycle d'entraînement / déploiement.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.drift.monitor import run_drift_check  # noqa: E402
from src.utils.helpers import load_config  # noqa: E402


def main() -> int:
    cfg = load_config()
    db_path = Path(__file__).resolve().parents[1] / cfg["app"]["db_path"]
    limit = None
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])
    report = run_drift_check(db_path, cfg, limit=limit)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if report["drifted"] else 0


if __name__ == "__main__":
    sys.exit(main())
