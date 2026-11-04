"""Tests du générateur et de la préparation des données."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.data.generate_data import generate_synthetic_transactions
from src.data.prepare_data import build_preprocessor, clean_dataframe
from src.utils.helpers import CATEGORICAL_FEATURES, FEATURE_ORDER, NUMERIC_FEATURES, TARGET


@pytest.fixture(scope="module")
def sample_df():
    return generate_synthetic_transactions(n_samples=6000, fraud_ratio=0.02, seed=7)


def test_columns_and_order(sample_df):
    assert list(sample_df.columns) == FEATURE_ORDER + [TARGET]


def test_no_missing_values(sample_df):
    assert not sample_df.isna().any().any()


def test_target_binary(sample_df):
    assert set(sample_df[TARGET].unique()) <= {0, 1}


def test_imbalance_ratio(sample_df):
    # Le taux de fraude doit rester proche du ratio demandé (fort déséquilibre)
    rate = sample_df[TARGET].mean()
    assert 0.015 <= rate <= 0.025


def test_fraud_characteristics_differ(sample_df):
    """Les fraudes présentent des montants et distances plus élevés."""
    fraud = sample_df[sample_df[TARGET] == 1]
    legit = sample_df[sample_df[TARGET] == 0]
    assert fraud["amount"].median() > legit["amount"].median()
    assert fraud["distance_from_home"].median() > legit["distance_from_home"].median()


def test_categories_in_allowed_sets(sample_df):
    from src.utils.helpers import MERCHANT_CATEGORIES, TRANSACTION_TYPES
    assert set(sample_df["merchant_category"]) <= set(MERCHANT_CATEGORIES)
    assert set(sample_df["transaction_type"]) <= set(TRANSACTION_TYPES)


def test_drift_changes_distributions():
    """Le mode drift modifie significativement les distributions."""
    normal = generate_synthetic_transactions(4000, 0.05, seed=3, drift=False)
    drifted = generate_synthetic_transactions(4000, 0.05, seed=3, drift=True, drift_level=1.0)
    # La part du canal « online » augmente avec la dérive
    assert (
        (drifted["transaction_type"] == "online").mean()
        > (normal["transaction_type"] == "online").mean()
    )
    assert drifted["amount"].median() > normal["amount"].median()


def test_clean_dataframe_clips_outliers():
    df = pd.DataFrame(
        {
            **{
                f: np.array([1.0, 2.0, 1e9])
                for f in ["amount", "time_since_last_tx", "distance_from_home",
                          "ratio_amount_median", "location_risk_score",
                          "avg_amount_30d"]
            },
            "hour": [10, 11, 12],
            "nb_tx_24h": [1, 2, 3],
            "nb_tx_7d": [5, 6, 7],
            "account_age_days": [100, 200, 300],
            "merchant_category": ["grocery", "grocery", "grocery"],
            "transaction_type": ["chip", "chip", "chip"],
            TARGET: [0, 0, 1],
        }
    )
    cleaned = clean_dataframe(df)
    assert cleaned["amount"].max() <= 30000
    assert len(cleaned) == 3


def test_preprocessor_output_shape():
    df = generate_synthetic_transactions(500, 0.05, seed=1)
    df = clean_dataframe(df)
    pre = build_preprocessor()
    X = pre.fit_transform(df[FEATURE_ORDER])
    assert X.shape[0] == len(df)
    # 10 numériques standardisés + one-hot des 2 catégorielles
    n_expected = len(NUMERIC_FEATURES) + len(CATEGORICAL_FEATURES) * 0 \
        + sum(df[c].nunique() for c in CATEGORICAL_FEATURES)
    assert X.shape[1] == n_expected
