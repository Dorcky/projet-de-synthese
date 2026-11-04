#!/usr/bin/env python3
"""Pipeline CI de bout en bout : données → préparation → entraînement →
évaluation → validation baseline → artefacts (modèle, métriques, rapport CML).

Usage :
    python scripts/run_pipeline.py                    # exécution complète
    python scripts/run_pipeline.py --fast             # petit jeu de données (tests)
    python scripts/run_pipeline.py --seed 123         # nouvelle itération (boucle CD)
    python scripts/run_pipeline.py --skip-generate    # réutilise data/raw existant

Sortie : code 0 si la baseline est atteinte, 1 sinon (le job CI échoue et
bloque le packaging Docker d'un modèle insuffisant).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import joblib  # noqa: E402
import numpy as np  # noqa: E402

from src.data.generate_data import generate_dataset  # noqa: E402
from src.data.prepare_data import prepare_data  # noqa: E402
from src.models.evaluate import (  # noqa: E402
    aggregate_feature_importance,
    build_reference_stats,
    evaluate_model,
    plot_class_distribution,
    plot_confusion_matrix,
    plot_feature_importance,
    plot_roc_pr_curves,
)
from src.models.report import generate_report_file  # noqa: E402
from src.models.train import select_best_model, train_models  # noqa: E402
from src.models.validate import check_baseline  # noqa: E402
from src.utils.helpers import (  # noqa: E402
    append_registry,
    ensure_dirs,
    load_json,
    load_config,
    next_model_version,
    p,
    save_json,
    utc_now_iso,
)


def run_pipeline(
    seed: int | None = None,
    skip_generate: bool = False,
    n_samples: int | None = None,
    fraud_ratio: float | None = None,
) -> dict:
    """Exécute le pipeline complet et retourne les métriques de test."""
    cfg = load_config()
    if n_samples:
        cfg["data"]["n_samples"] = int(n_samples)
    if fraud_ratio:
        cfg["data"]["fraud_ratio"] = float(fraud_ratio)
    ensure_dirs(cfg)

    # 1) Données ------------------------------------------------------------
    if not skip_generate:
        df = generate_dataset(cfg, seed=seed)
        raw_path = p(cfg["paths"]["data_raw"])
        df.to_csv(raw_path, index=False)
        print(f"[data] {len(df):,} transactions générées "
              f"({int(df['is_fraud'].sum())} fraudes)")
    else:
        print("[data] Génération ignorée (--skip-generate), réutilisation des données.")

    # 2) Préparation ----------------------------------------------------------
    prep = prepare_data(cfg)
    split_info = prep["info"]
    splits = prep["splits"]

    # 3) Entraînement + seuil optimal ----------------------------------------
    fitted, results = train_models(cfg)
    best = select_best_model(results, cfg)
    print(f"[train] Modèle sélectionné : {best['name']} "
          f"(seuil={best['threshold']:.2f}, {best['strategy']})")

    # 4) Évaluation sur le jeu de test isolé ----------------------------------
    processed = p(cfg["paths"]["data_processed"])
    X_test = np.load(processed / "X_test.npy")
    y_test = np.load(processed / "y_test.npy")
    test_metrics = evaluate_model(fitted[best["name"]], best["threshold"], X_test, y_test)
    baseline = check_baseline(test_metrics, cfg["baseline"])

    # 5) Importance des variables ---------------------------------------------
    preprocessor = joblib.load(p(cfg["paths"]["models_dir"], "preprocessor.joblib"))
    feature_names = load_json(processed / "feature_names.json")["feature_names"]
    best_model = fitted[best["name"]]
    if hasattr(best_model, "feature_importances_"):
        importance = aggregate_feature_importance(
            feature_names, best_model.feature_importances_
        )
        importance_source = best["name"]
    else:  # repli si le modèle ne fournit pas d'importances natives
        importance = aggregate_feature_importance(
            feature_names, fitted["RandomForest"].feature_importances_
        )
        importance_source = "RandomForest"

    # 6) Version + artefacts ----------------------------------------------------
    models_dir = p(cfg["paths"]["models_dir"])
    version, iteration = next_model_version(models_dir)

    metrics = {
        "generated_at": utc_now_iso(),
        "model_version": version,
        "iteration": iteration,
        "best_model": best["name"],
        "threshold": best["threshold"],
        "threshold_strategy": best["strategy"],
        "importance_source": importance_source,
        "dataset": split_info,
        "models_compared": [
            {**r, "selected": r["name"] == best["name"]} for r in results
        ],
        "test": test_metrics,
        "baseline": baseline,
        "feature_importance": importance,
    }
    metadata = {
        "model_version": version,
        "iteration": iteration,
        "trained_at": utc_now_iso(),
        "algorithm": best["name"],
        "threshold": best["threshold"],
        "params": cfg["models"][  # paramètres effectifs du modèle retenu
            "random_forest" if best["name"] == "RandomForest" else "xgboost"
        ],
        "data": {
            "n_samples": cfg["data"]["n_samples"],
            "fraud_ratio": cfg["data"]["fraud_ratio"],
            "random_state": seed if seed is not None else cfg["data"]["random_state"],
        },
        "features": {
            "numeric": [
                "amount", "time_since_last_tx", "distance_from_home",
                "ratio_amount_median", "nb_tx_24h", "nb_tx_7d",
                "account_age_days", "avg_amount_30d", "hour",
                "location_risk_score",
            ],
            "categorical": ["merchant_category", "transaction_type"],
        },
    }

    save_json(metrics, p(cfg["paths"]["reports_dir"], "metrics.json"))
    save_json(metadata, models_dir / "metadata.json")

    # Modèle final : préprocesseur + modèle + seuil (auto-suffisant pour Flask)
    joblib.dump(
        {
            "preprocessor": preprocessor,
            "model": best_model,
            "threshold": best["threshold"],
            "metadata": {
                "model_version": version,
                "algorithm": best["name"],
                "threshold": best["threshold"],
                "feature_order": metadata["features"],
            },
        },
        models_dir / "model_final.joblib",
    )

    # 7) Statistiques de référence pour le drift -------------------------------
    X_train_t = np.load(processed / "X_train.npy")
    y_pred_train = (
        best_model.predict_proba(X_train_t)[:, 1] >= best["threshold"]
    ).astype(int)
    reference_stats = build_reference_stats(
        splits["X_train"], splits["y_train"], y_pred_train, version,
        seed=cfg["data"]["random_state"] + iteration,
    )
    save_json(reference_stats, models_dir / "reference_stats.json")

    # 8) Figures du rapport -------------------------------------------------------
    plot_class_distribution(splits["y_train"], cfg)
    plot_confusion_matrix(test_metrics["confusion_matrix"], cfg)
    plot_feature_importance(importance, cfg)
    plot_roc_pr_curves(best_model, X_test, y_test, cfg)

    # 9) Rapport CML ---------------------------------------------------------------
    generate_report_file(metrics, metadata, cfg)

    # 10) Registre des itérations ----------------------------------------------------
    append_registry(models_dir, {
        "version": version,
        "trained_at": utc_now_iso(),
        "algorithm": best["name"],
        "threshold": best["threshold"],
        "test_recall": test_metrics["recall_fraud"],
        "test_precision": test_metrics["precision_fraud"],
        "test_f1": test_metrics["f1_fraud"],
        "validation_passed": baseline["passed"],
    })

    # 11) Synthèse ---------------------------------------------------------------------
    cm = test_metrics["confusion_matrix"]
    print("\n================ SYNTHÈSE ================")
    print(f"Version          : {version} ({best['name']}, seuil {best['threshold']:.2f})")
    print(f"Rappel fraude    : {test_metrics['recall_fraud']:.4f} "
          f"(baseline ≥ {cfg['baseline']['recall_min']})")
    print(f"F1 fraude        : {test_metrics['f1_fraud']:.4f} "
          f"(baseline ≥ {cfg['baseline']['f1_min']})")
    print(f"Précision fraude : {test_metrics['precision_fraud']:.4f} "
          f"(baseline ≥ {cfg['baseline']['precision_min']})")
    print(f"Confusion        : TN={cm['tn']} FP={cm['fp']} FN={cm['fn']} TP={cm['tp']}")
    print(f"Baseline         : {'ATTEINTE ✅' if baseline['passed'] else 'NON ATTEINTE ❌'}")
    print("==========================================\n")
    return metrics


def main() -> int:
    parser = argparse.ArgumentParser(description="Pipeline MLOps de détection de fraude")
    parser.add_argument("--seed", type=int, default=None,
                        help="Graine aléatoire (nouvelle itération)")
    parser.add_argument("--n-samples", type=int, default=None)
    parser.add_argument("--fraud-ratio", type=float, default=None)
    parser.add_argument("--fast", action="store_true",
                        help="Petit jeu de données pour les tests")
    parser.add_argument("--skip-generate", action="store_true")
    args = parser.parse_args()

    n_samples = args.n_samples
    if args.fast:
        n_samples = n_samples or 4000

    metrics = run_pipeline(
        seed=args.seed,
        skip_generate=args.skip_generate,
        n_samples=n_samples,
        fraud_ratio=args.fraud_ratio,
    )
    return 0 if metrics["baseline"]["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
