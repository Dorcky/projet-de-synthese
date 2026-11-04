"""Entraînement des modèles de classification (Random Forest / XGBoost).

Le fort déséquilibre des classes est traité par pondération :
- `class_weight="balanced"` pour Random Forest ;
- `scale_pos_weight = n_negatifs / n_positifs` pour XGBoost.

Chaque modèle est entraîné sur le jeu d'entraînement, puis un **seuil de
décision optimal** est recherché sur le jeu de validation : on maximise le
F1-score sous contrainte d'un rappel ≥ `threshold.recall_target` (0.85)
sur la classe frauduleuse — les faux négatifs étant les erreurs les plus
coûteuses en détection de fraude.
"""
from __future__ import annotations

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score

from src.utils.helpers import p

try:  # XGBoost est l'alternative performante pour les classes déséquilibrées
    from xgboost import XGBClassifier
    XGBOOST_AVAILABLE = True
except ImportError:  # pragma: no cover - repli si xgboost absent
    XGBOOST_AVAILABLE = False


def build_models(cfg: dict) -> dict[str, object]:
    """Instancie les modèles décrits dans la configuration."""
    params_rf = cfg["models"]["random_forest"]
    models: dict[str, object] = {
        "RandomForest": RandomForestClassifier(
            n_estimators=params_rf["n_estimators"],
            max_depth=params_rf["max_depth"],
            min_samples_leaf=params_rf["min_samples_leaf"],
            class_weight=params_rf["class_weight"],
            random_state=cfg["data"]["random_state"],
            n_jobs=-1,
        )
    }
    if XGBOOST_AVAILABLE:
        params_xgb = cfg["models"]["xgboost"]
        models["XGBoost"] = XGBClassifier(
            n_estimators=params_xgb["n_estimators"],
            learning_rate=params_xgb["learning_rate"],
            max_depth=params_xgb["max_depth"],
            subsample=params_xgb["subsample"],
            colsample_bytree=params_xgb["colsample_bytree"],
            eval_metric=params_xgb["eval_metric"],
            random_state=cfg["data"]["random_state"],
            n_jobs=-1,
            tree_method="hist",
        )
    return models


def optimize_threshold(
    y_true: np.ndarray,
    proba: np.ndarray,
    cfg: dict,
) -> dict:
    """Recherche le seuil maximisant le F1 sous contrainte rappel ≥ cible.

    Si aucune valeur ne satisfait la contrainte, on retourne le seuil
    maximisant simplement le rappel (priorité à la détection).
    """
    thr_cfg = cfg["threshold"]
    recall_target = float(thr_cfg["recall_target"])
    grid = np.arange(
        float(thr_cfg["search_min"]),
        float(thr_cfg["search_max"]) + 1e-9,
        float(thr_cfg["search_step"]),
    )

    best_constrained: tuple[float, float, float] | None = None
    best_recall: tuple[float, float, float] = (0.5, -1.0, -1.0)
    for t in grid:
        pred = (proba >= t).astype(int)
        rec = recall_score(y_true, pred, zero_division=0)
        f1 = f1_score(y_true, pred, zero_division=0)
        if rec >= recall_target and pred.sum() > 0:
            if best_constrained is None or f1 > best_constrained[1]:
                best_constrained = (float(t), float(f1), float(rec))
        if rec > best_recall[2] or (rec == best_recall[2] and f1 > best_recall[1]):
            best_recall = (float(t), float(f1), float(rec))

    if best_constrained is not None:
        threshold, f1, rec = best_constrained
        strategy = "F1 maximisé sous contrainte de rappel"
    else:
        threshold, f1, rec = best_recall
        strategy = "repli : rappel maximisé (contrainte non atteignable)"
    return {"threshold": threshold, "val_f1": f1, "val_recall": rec, "strategy": strategy}


def train_models(cfg: dict) -> tuple[dict[str, object], list[dict]]:
    """Charge les données préparées, entraîne tous les modèles, optimise les seuils.

    Returns
    -------
    (fitted, results) :
        fitted : {nom: modèle ajusté}
        results : [{name, threshold, val_metrics, strategy}]
    """
    processed = p(cfg["paths"]["data_processed"])
    X_train = np.load(processed / "X_train.npy")
    y_train = np.load(processed / "y_train.npy")
    X_val = np.load(processed / "X_val.npy")
    y_val = np.load(processed / "y_val.npy")

    pos_weight = float((y_train == 0).sum()) / max(int((y_train == 1).sum()), 1)
    fitted: dict[str, object] = {}
    results: list[dict] = []

    for name, model in build_models(cfg).items():
        print(f"[train] Entraînement de {name} "
              f"({X_train.shape[0]:,} obs., {int(y_train.sum())} fraudes)...")
        if name == "XGBoost":
            model.set_params(scale_pos_weight=pos_weight)
        model.fit(X_train, y_train)
        proba = model.predict_proba(X_val)[:, 1]
        thr_info = optimize_threshold(y_val, proba, cfg)

        pred = (proba >= thr_info["threshold"]).astype(int)
        val_metrics = {
            "recall": float(recall_score(y_val, pred, zero_division=0)),
            "precision": float(precision_score(y_val, pred, zero_division=0)),
            "f1": float(f1_score(y_val, pred, zero_division=0)),
            "roc_auc": float(roc_auc_score(y_val, proba)),
        }
        fitted[name] = model
        results.append({
            "name": name,
            "threshold": thr_info["threshold"],
            "val_metrics": val_metrics,
            "strategy": thr_info["strategy"],
        })
        print(
            f"[train] {name:>13} — val recall={val_metrics['recall']:.3f} "
            f"precision={val_metrics['precision']:.3f} f1={val_metrics['f1']:.3f} "
            f"AUC={val_metrics['roc_auc']:.3f} | seuil={thr_info['threshold']:.2f}"
        )
    return fitted, results


def select_best_model(results: list[dict], cfg: dict) -> dict:
    """Sélectionne le meilleur modèle : F1 max parmi ceux atteignant le rappel cible."""
    target = float(cfg["threshold"]["recall_target"])
    eligible = [r for r in results if r["val_metrics"]["recall"] >= target]
    pool = eligible if eligible else results
    return max(pool, key=lambda r: r["val_metrics"]["f1"])
