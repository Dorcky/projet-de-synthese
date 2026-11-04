"""Évaluation : métriques de test, importance des variables, figures.

Dans un contexte de détection de fraude, les **faux négatifs** (fraudes non
détectées) sont les erreurs les plus coûteuses : le rappel sur la classe
frauduleuse est la métrique prioritaire, suivi du F1-score et de la précision
(pour limiter les transactions légitimes bloquées). L'exactitude globale
(accuracy) est trompeuse avec un déséquilibre ~99.3 % / 0.7 %.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
    precision_recall_curve,
)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from src.utils.helpers import (
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
    TARGET,
    p,
)

EPS = 1e-9


def evaluate_model(model, threshold: float, X: np.ndarray, y: np.ndarray) -> dict:
    """Évaluation complète d'un modèle à seuil de décision fixé."""
    proba = model.predict_proba(X)[:, 1]
    pred = (proba >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {
        "accuracy": float((pred == y).mean()),
        "recall_fraud": float(recall_score(y, pred, pos_label=1, zero_division=0)),
        "precision_fraud": float(precision_score(y, pred, pos_label=1, zero_division=0)),
        "f1_fraud": float(f1_score(y, pred, pos_label=1, zero_division=0)),
        "recall_legit": float(recall_score(y, pred, pos_label=0, zero_division=0)),
        "precision_legit": float(precision_score(y, pred, pos_label=0, zero_division=0)),
        "f1_legit": float(f1_score(y, pred, pos_label=0, zero_division=0)),
        "f1_macro": float(f1_score(y, pred, average="macro", zero_division=0)),
        "roc_auc": float(roc_auc_score(y, proba)),
        "average_precision": float(average_precision_score(y, proba)),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "fraud_rate_predicted": float(pred.mean()),
        "n_false_negatives": int(fn),
        "n_false_positives": int(fp),
    }


def aggregate_feature_importance(
    feature_names: list[str], importances: np.ndarray
) -> list[dict]:
    """Regroupe les importances one-hot par variable d'origine, normalisées à 1."""
    agg: dict[str, float] = {}
    for name, imp in zip(feature_names, importances):
        name = str(name)
        if name.startswith("num__"):
            feat = name[len("num__"):]
        elif name.startswith("cat__"):
            rest = name[len("cat__"):]
            feat = next(
                (c for c in CATEGORICAL_FEATURES if rest.startswith(c + "_")), rest
            )
        else:
            feat = name
        agg[feat] = agg.get(feat, 0.0) + float(imp)
    total = sum(agg.values()) or 1.0
    ranked = sorted(
        ({"feature": k, "importance": round(v / total, 4)} for k, v in agg.items()),
        key=lambda d: -d["importance"],
    )
    return ranked


# ---------------------------------------------------------------------------
# Figures du rapport CML
# ---------------------------------------------------------------------------
_ACCENT = "#0f766e"   # teal sobre
_ALERT = "#b91c1c"    # rouge sobre
_NEUTRAL = "#64748b"


def _save(fig, cfg: dict, filename: str) -> str:
    out = p(cfg["paths"]["reports_dir"], "figures", filename)
    fig.tight_layout()
    fig.savefig(out, dpi=130, bbox_inches="tight")
    plt.close(fig)
    return f"figures/{filename}"


def plot_class_distribution(y_train: np.ndarray, cfg: dict) -> str:
    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    counts = [int((y_train == 0).sum()), int((y_train == 1).sum())]
    bars = ax.bar(["Légitime (0)", "Fraude (1)"], counts, color=[_NEUTRAL, _ALERT])
    for bar, cnt in zip(bars, counts):
        ax.annotate(f"{cnt:,}", (bar.get_x() + bar.get_width() / 2, cnt),
                    ha="center", va="bottom", fontsize=10)
    ax.set_title("Déséquilibre des classes (jeu d'entraînement)")
    ax.set_ylabel("Nombre de transactions")
    ax.set_yscale("log")
    ax.grid(axis="y", alpha=0.3)
    return _save(fig, cfg, "class_distribution.png")


def plot_confusion_matrix(cm: dict, cfg: dict) -> str:
    matrix = np.array([[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]])
    fig, ax = plt.subplots(figsize=(4.8, 4.0))
    im = ax.imshow(matrix, cmap="Greens")
    ax.set_xticks([0, 1], labels=["Prédit légitime", "Prédit fraude"])
    ax.set_yticks([0, 1], labels=["Réel légitime", "Réel fraude"])
    total = matrix.sum() or 1
    for i in range(2):
        for j in range(2):
            ax.text(
                j, i, f"{matrix[i, j]:,}\n({matrix[i, j] / total:.2%})",
                ha="center", va="center",
                color="white" if matrix[i, j] > matrix.max() / 2 else "black",
                fontsize=11,
            )
    ax.set_title("Matrice de confusion (jeu de test)")
    fig.colorbar(im, ax=ax, shrink=0.8)
    return _save(fig, cfg, "confusion_matrix.png")


def plot_feature_importance(importance: list[dict], cfg: dict, top: int = 12) -> str:
    top_rows = importance[:top][::-1]
    labels = [r["feature"] for r in top_rows]
    values = [r["importance"] for r in top_rows]
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.barh(labels, values, color=_ACCENT)
    ax.set_xlabel("Importance normalisée")
    ax.set_title("Importance des variables (modèle sélectionné)")
    ax.grid(axis="x", alpha=0.3)
    return _save(fig, cfg, "feature_importance.png")


def plot_roc_pr_curves(model, X_test: np.ndarray, y_test: np.ndarray, cfg: dict) -> str:
    proba = model.predict_proba(X_test)[:, 1]
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2))

    fpr, tpr, _ = roc_curve(y_test, proba)
    axes[0].plot(fpr, tpr, color=_ACCENT, lw=2,
                 label=f"AUC = {roc_auc_score(y_test, proba):.3f}")
    axes[0].plot([0, 1], [0, 1], ls="--", color=_NEUTRAL, lw=1, label="Aléatoire")
    axes[0].set_xlabel("Taux de faux positifs")
    axes[0].set_ylabel("Taux de vrais positifs (rappel)")
    axes[0].set_title("Courbe ROC")
    axes[0].legend()
    axes[0].grid(alpha=0.3)

    prec, rec, _ = precision_recall_curve(y_test, proba)
    axes[1].plot(rec, prec, color=_ALERT, lw=2,
                 label=f"AP = {average_precision_score(y_test, proba):.3f}")
    base = float(np.mean(y_test))
    axes[1].axhline(base, ls="--", color=_NEUTRAL, lw=1,
                    label=f"Taux de fraude = {base:.3%}")
    axes[1].set_xlabel("Rappel")
    axes[1].set_ylabel("Précision")
    axes[1].set_title("Courbe Précision-Rappel")
    axes[1].legend()
    axes[1].grid(alpha=0.3)
    return _save(fig, cfg, "roc_pr_curves.png")


# ---------------------------------------------------------------------------
# Statistiques de référence pour la détection de drift
# ---------------------------------------------------------------------------
def build_reference_stats(
    train_df: pd.DataFrame,
    y_train: np.ndarray,
    y_pred_train: np.ndarray,
    model_version: str,
    ks_sample_size: int = 2000,
    seed: int = 42,
) -> dict:
    """Statistiques du jeu d'entraînement servant de référence au drift.

    - variables numériques : tranches par quantiles (PSI), moyenne/écart-type
      et un échantillon (test de Kolmogorov-Smirnov) ;
    - variables catégorielles : distribution des modalités ;
    - taux de fraude réel et taux de fraude **prédit** par le modèle sur le train.
    """
    rng = np.random.default_rng(seed)
    stats: dict = {
        "model_version": model_version,
        "train_fraud_rate": float(np.mean(y_train)),
        "ref_predicted_fraud_rate": float(np.mean(y_pred_train)),
        "numeric": {},
        "categorical": {},
    }
    for feat in NUMERIC_FEATURES:
        values = train_df[feat].to_numpy(dtype=float)
        quantiles = np.quantile(values, [0, 0.05, 0.25, 0.50, 0.75, 0.95, 1.0])
        edges = np.unique(quantiles)
        edges[0], edges[-1] = -np.inf, np.inf
        props = np.histogram(values, bins=edges)[0] / len(values)
        sample = rng.choice(values, size=min(ks_sample_size, len(values)), replace=False)
        stats["numeric"][feat] = {
            "edges": [float(e) for e in edges],
            "props": [float(pr) for pr in props],
            "sample": [float(s) for s in sample],
            "mean": float(values.mean()),
            "std": float(values.std()),
        }
    for feat in CATEGORICAL_FEATURES:
        counts = train_df[feat].value_counts(normalize=True)
        stats["categorical"][feat] = {str(k): float(v) for k, v in counts.items()}
    return stats
