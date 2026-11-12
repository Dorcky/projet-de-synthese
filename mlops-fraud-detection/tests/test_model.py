"""Tests du modèle : seuil optimal, baseline, drift, API Flask."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.drift.detect_drift import compute_psi, detect_drift
from src.models.evaluate import aggregate_feature_importance, build_reference_stats
from src.models.train import optimize_threshold
from src.models.validate import check_baseline
from src.utils.helpers import FEATURE_ORDER


# ---------------------------------------------------------------------------
# Seuil de décision
# ---------------------------------------------------------------------------
def test_optimize_threshold_meets_recall_constraint():
    rng = np.random.default_rng(0)
    y = np.array([0] * 90 + [1] * 10)
    proba = np.empty(100)
    proba[y == 1] = rng.uniform(0.6, 0.95, 10)
    proba[y == 0] = rng.uniform(0.0, 0.4, 90)
    result = optimize_threshold(y, proba, {"threshold": {
        "search_min": 0.05, "search_max": 0.95, "search_step": 0.01,
        "recall_target": 0.85,
    }})
    assert result["val_recall"] >= 0.85
    assert 0.05 <= result["threshold"] <= 0.95


def test_optimize_threshold_fallback_maximizes_recall():
    # Cas pathologique : probas de fraude sous le minimum de la grille —
    # aucune contrainte atteignable, repli sur le rappel maximal
    y = np.array([0] * 90 + [1] * 10)
    proba = np.where(y == 1, 0.01, 0.99)
    result = optimize_threshold(y, proba, {"threshold": {
        "search_min": 0.05, "search_max": 0.95, "search_step": 0.01,
        "recall_target": 0.85,
    }})
    assert result["strategy"].startswith("repli")


# ---------------------------------------------------------------------------
# Baseline
# ---------------------------------------------------------------------------
BASELINE_CFG = {"recall_min": 0.85, "f1_min": 0.80, "precision_min": 0.55}


def test_baseline_pass():
    metrics = {"recall_fraud": 0.92, "f1_fraud": 0.85, "precision_fraud": 0.70}
    assert check_baseline(metrics, BASELINE_CFG)["passed"] is True


def test_baseline_blocks_low_recall():
    metrics = {"recall_fraud": 0.60, "f1_fraud": 0.85, "precision_fraud": 0.99}
    result = check_baseline(metrics, BASELINE_CFG)
    assert result["passed"] is False
    assert not result["checks"][0]["passed"]


def test_baseline_blocks_low_f1():
    metrics = {"recall_fraud": 0.95, "f1_fraud": 0.50, "precision_fraud": 0.40}
    assert check_baseline(metrics, BASELINE_CFG)["passed"] is False


# ---------------------------------------------------------------------------
# Importance des variables (agrégation one-hot)
# ---------------------------------------------------------------------------
def test_aggregate_importance():
    names = ["num__amount", "num__hour", "cat__merchant_category_grocery",
             "cat__merchant_category_fuel", "cat__transaction_type_online"]
    importances = np.array([0.4, 0.2, 0.2, 0.1, 0.1])
    agg = aggregate_feature_importance(names, importances)
    top = agg[0]
    assert top["feature"] == "amount"
    assert abs(sum(r["importance"] for r in agg) - 1.0) < 1e-6
    merchant = next(r for r in agg if r["feature"] == "merchant_category")
    assert merchant["importance"] == pytest.approx(0.3, abs=1e-6)


# ---------------------------------------------------------------------------
# Drift
# ---------------------------------------------------------------------------
def _reference_from_frame(df: pd.DataFrame) -> dict:
    y = df["is_fraud"].to_numpy()
    return build_reference_stats(df, y, y, "vTEST", ks_sample_size=500, seed=0)


def test_psi_identical_distributions_near_zero():
    rng = np.random.default_rng(4)
    values = rng.normal(0, 1, 10000)
    edges = [-np.inf, np.quantile(values, 0.25), np.quantile(values, 0.5),
             np.quantile(values, 0.75), np.inf]
    props = np.histogram(values, bins=edges)[0] / len(values)
    assert compute_psi(props, props) < 1e-3


def test_detect_drift_flags_shifted_data():
    from src.data.generate_data import generate_synthetic_transactions
    normal = generate_synthetic_transactions(3000, 0.05, seed=11)
    ref = _reference_from_frame(normal)
    drifted = generate_synthetic_transactions(1500, 0.10, seed=12, drift=True, drift_level=1.0)
    report = detect_drift(ref, drifted[FEATURE_ORDER], drifted["is_fraud"].to_numpy(), {
        "psi_warning": 0.10, "psi_alert": 0.20, "ks_alpha": 0.05,
        "tv_alert": 0.20, "min_drifted_features": 2,
        "fraud_rate_relative_change": 0.5,
    })
    assert report["drifted"] is True
    assert report["n_drifted_features"] >= 2


def test_detect_drift_stable_on_same_distribution():
    from src.data.generate_data import generate_synthetic_transactions
    normal = generate_synthetic_transactions(3000, 0.05, seed=11)
    ref = _reference_from_frame(normal)
    fresh = generate_synthetic_transactions(1500, 0.05, seed=99)
    report = detect_drift(ref, fresh[FEATURE_ORDER], fresh["is_fraud"].to_numpy(), {
        "psi_warning": 0.10, "psi_alert": 0.20, "ks_alpha": 0.05,
        "tv_alert": 0.20, "min_drifted_features": 2,
        "fraud_rate_relative_change": 0.5,
    })
    assert report["drifted"] is False


# ---------------------------------------------------------------------------
# API Flask (nécessite un modèle entraîné — skips si artefacts absents)
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def client(tmp_path_factory):
    from pathlib import Path

    model_path = Path(__file__).resolve().parents[1] / "models" / "model_final.joblib"
    if not model_path.exists():
        pytest.skip("Modèle non entraîné — lancez scripts/run_pipeline.py")
    from app import create_app
    db_path = tmp_path_factory.mktemp("db") / "test_app.db"
    app = create_app(db_path=str(db_path))
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


VALID_PAYLOAD = {
    "amount": 2500.0, "hour": 3, "time_since_last_tx": 5.0,
    "distance_from_home": 180.0, "ratio_amount_median": 9.5,
    "nb_tx_24h": 14, "nb_tx_7d": 40, "account_age_days": 90,
    "avg_amount_30d": 40.0, "location_risk_score": 0.8,
    "merchant_category": "online_shopping", "transaction_type": "online",
}


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.get_json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True


def test_predict_valid(client):
    res = client.post("/api/predict", json=VALID_PAYLOAD)
    assert res.status_code == 200
    body = res.get_json()
    assert body["prediction"] in (0, 1)
    assert 0.0 <= body["fraud_probability"] <= 1.0
    assert body["label"] in ("Légitime", "Frauduleuse")


def test_predict_obvious_fraud_flagged(client):
    res = client.post("/api/predict", json=VALID_PAYLOAD)
    body = res.get_json()
    assert body["prediction"] == 1  # transaction très atypique


def test_predict_missing_field_rejected(client):
    payload = {k: v for k, v in VALID_PAYLOAD.items() if k != "amount"}
    res = client.post("/api/predict", json=payload)
    assert res.status_code == 400
    assert any("amount" in e for e in res.get_json()["details"])


def test_predict_out_of_range_rejected(client):
    res = client.post("/api/predict", json={**VALID_PAYLOAD, "hour": 47})
    assert res.status_code == 400


def test_predict_unknown_category_rejected(client):
    res = client.post("/api/predict",
                      json={**VALID_PAYLOAD, "merchant_category": "casino_en_ligne"})
    assert res.status_code == 400
