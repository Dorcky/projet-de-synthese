"""Détection du Data Drift entre l'entraînement et la production.

Le drift correspond à une évolution de la distribution des données entre
l'entraînement et la production (nouveaux comportements de fraude,
saisonnalité, évolution des habitudes de paiement...). Deux familles de
tests sont utilisées :

- **PSI** (Population Stability Index) sur les variables numériques,
  calculé sur des tranches par quantiles du jeu d'entraînement :
  PSI < 0.10 stable · 0.10–0.20 alerte · > 0.20 dérive ;
- **Test de Kolmogorov-Smirnov** (scipy) en complément statistique ;
- **Distance totale de variation (TV)** pour les variables catégorielles ;
- **Dérive des prédictions** : variation relative du taux de fraude prédit.

Une alerte globale est levée si au moins `min_drifted_features` variables
sont en dérive **ou** si le taux de fraude prédit change anormalement. Elle
déclenche alors une nouvelle itération du pipeline (boucle CD).
"""
from __future__ import annotations

import numpy as np
from pathlib import Path
import pandas as pd

try:
    from scipy import stats as scipy_stats
    SCIPY_AVAILABLE = True
except ImportError:  # pragma: no cover
    SCIPY_AVAILABLE = False

EPS = 1e-6


def compute_psi(expected: list[float] | np.ndarray,
                actual: list[float] | np.ndarray) -> float:
    """PSI = Σ (actuel − attendu) · ln(actuel / attendu)."""
    expected = np.asarray(expected, dtype=float) + EPS
    actual = np.asarray(actual, dtype=float) + EPS
    expected = expected / expected.sum()
    actual = actual / actual.sum()
    return float(np.sum((actual - expected) * np.log(actual / expected)))


def _numeric_psi(ref: dict, values: np.ndarray) -> float:
    edges = np.asarray(ref["edges"], dtype=float)
    live_props = np.histogram(values, bins=edges)[0] / max(len(values), 1)
    return compute_psi(ref["props"], live_props)


def _ks_test(ref_sample: list[float], values: np.ndarray) -> tuple[float, float] | None:
    if not SCIPY_AVAILABLE or len(ref_sample) < 30 or len(values) < 30:
        return None
    result = scipy_stats.ks_2samp(np.asarray(ref_sample), values)
    return float(result.statistic), float(result.pvalue)


def _total_variation(ref_probs: dict[str, float], series: pd.Series) -> float:
    live_counts = series.value_counts(normalize=True)
    categories = set(ref_probs) | set(live_counts.index.astype(str))
    tv = sum(
        abs(ref_probs.get(c, 0.0) - float(live_counts.get(c, 0.0)))
        for c in categories
    )
    return float(tv) / 2.0


def _status_from_psi(psi: float, cfg: dict) -> str:
    if psi >= float(cfg["psi_alert"]):
        return "drift"
    if psi >= float(cfg["psi_warning"]):
        return "warning"
    return "stable"


def detect_drift(
    reference_stats: dict,
    live_df: pd.DataFrame,
    live_predictions: np.ndarray,
    cfg: dict,
) -> dict:
    """Compare les requêtes de production aux statistiques de référence.

    Parameters
    ----------
    reference_stats : sortie de `build_reference_stats` (entraînement).
    live_df : DataFrame des variables d'entrée des requêtes stockées.
    live_predictions : prédictions (0/1) associées.
    cfg : section `drift` de la configuration.

    Returns
    -------
    dict : rapport complet (features, prédiction, verdict global, raisons).
    """
    from src.utils.helpers import CATEGORICAL_FEATURES, NUMERIC_FEATURES

    drift_cfg = cfg
    features_report: list[dict] = []
    reasons: list[str] = []

    # ----- Variables numériques : PSI + KS --------------------------------
    for feat in NUMERIC_FEATURES:
        if feat not in live_df.columns or feat not in reference_stats["numeric"]:
            continue
        values = live_df[feat].to_numpy(dtype=float)
        ref = reference_stats["numeric"][feat]
        psi = _numeric_psi(ref, values)
        ks = _ks_test(ref["sample"], values)
        status = _status_from_psi(psi, drift_cfg)
        row = {
            "feature": feat,
            "type": "numeric",
            "psi": round(psi, 4),
            "mean_reference": round(ref["mean"], 4),
            "mean_live": round(float(values.mean()), 4),
            "status": status,
        }
        if ks is not None:
            row["ks_stat"] = round(ks[0], 4)
            row["ks_pvalue"] = round(ks[1], 5)
            if status == "stable" and ks[1] < float(drift_cfg["ks_alpha"]) \
                    and psi >= float(drift_cfg["psi_warning"]):
                row["status"] = "drift"
        features_report.append(row)

    # ----- Variables catégorielles : distance TV ---------------------------
    for feat in CATEGORICAL_FEATURES:
        if feat not in live_df.columns or feat not in reference_stats["categorical"]:
            continue
        ref_probs = reference_stats["categorical"][feat]
        tv = _total_variation(ref_probs, live_df[feat].astype(str))
        status = "drift" if tv >= float(drift_cfg["tv_alert"]) else \
            ("warning" if tv >= float(drift_cfg["tv_alert"]) / 2 else "stable")
        features_report.append({
            "feature": feat,
            "type": "categorical",
            "total_variation": round(tv, 4),
            "status": status,
        })

    # ----- Dérive de la distribution des prédictions -----------------------
    expected_rate = float(reference_stats.get("ref_predicted_fraud_rate", 0.0))
    actual_rate = float(np.mean(live_predictions)) if len(live_predictions) else 0.0
    relative_change = (
        abs(actual_rate - expected_rate) / max(expected_rate, EPS)
        if expected_rate > 0 else 0.0
    )
    prediction_drifted = relative_change >= float(drift_cfg["fraud_rate_relative_change"])

    # ----- Verdict global ---------------------------------------------------
    drifted = [f for f in features_report if f["status"] == "drift"]
    warnings = [f for f in features_report if f["status"] == "warning"]
    global_drift = (
        len(drifted) >= int(drift_cfg["min_drifted_features"]) or prediction_drifted
    )
    if global_drift:
        if prediction_drifted:
            reasons.append(
                f"taux de fraude prédit {actual_rate:.2%} vs {expected_rate:.2%} "
                f"attendu (variation {relative_change:.0%})"
            )
        reasons += [f"{f['feature']} (PSI={f.get('psi', f.get('total_variation'))})"
                    for f in drifted]

    evidently_html = generate_evidently_report(reference_stats, live_df)

    return {
        "n_samples": int(len(live_df)),
        "reference_version": reference_stats.get("model_version", "unknown"),
        "features": features_report,
        "prediction": {
            "expected_rate": round(expected_rate, 5),
            "actual_rate": round(actual_rate, 5),
            "relative_change": round(relative_change, 4),
            "drifted": prediction_drifted,
        },
        "n_drifted_features": len(drifted),
        "n_warning_features": len(warnings),
        "drifted": bool(global_drift),
        "retrain_recommended": bool(global_drift),
        "reasons": reasons,
        "evidently_report_html": str(evidently_html) if evidently_html else None,
    }


# --- Evidently report integration ---
def generate_evidently_report(
    reference_stats: dict,
    live_df: pd.DataFrame,
    output_html: Path | None = None,
) -> Path | None:
    """Genere un rapport HTML Evidently 0.7+ en complement des tests PSI/KS/TV."""
    try:
        from evidently import DataDefinition, Dataset, Report
        from evidently.presets import DataDriftPreset
    except ImportError:
        return None

    try:
        numeric_ref = reference_stats.get("numeric", {})
        num_cols = [c for c in live_df.columns if c in numeric_ref and numeric_ref[c].get("sample")]
        if not num_cols or live_df.empty:
            return None

        min_len = min(len(numeric_ref[c]["sample"]) for c in num_cols)
        if min_len < 5:
            return None

        ref_data = {c: numeric_ref[c]["sample"][:min_len] for c in num_cols}
        ref_df = pd.DataFrame(ref_data)
        cur_df = live_df[num_cols].copy()

        definition = DataDefinition(numerical_columns=num_cols)
        ref_ds = Dataset.from_pandas(ref_df, data_definition=definition)
        cur_ds = Dataset.from_pandas(cur_df, data_definition=definition)

        report = Report([DataDriftPreset()])
        snapshot = report.run(current_data=cur_ds, reference_data=ref_ds)

        dest = output_html or (Path(__file__).resolve().parents[2] / "reports" / "evidently_drift_report.html")
        dest.parent.mkdir(parents=True, exist_ok=True)
        snapshot.save_html(str(dest))
        return dest
    except Exception:
        return None
