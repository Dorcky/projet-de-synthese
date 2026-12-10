"""Application Flask : interface utilisateur + API de prédiction.

- `/` et `/predict` : formulaire HTML de soumission d'une transaction ;
- `/api/predict` : API JSON (utilisée par le dashboard Next.js via proxy) ;
- `/api/simulate/live` : injection de trafic de production simulé ;
- `/api/drift/check` : détection de Data Drift sur les requêtes stockées ;
- `/api/retrain` : relance du pipeline (nouvelle itération, boucle CD).

Chaque prédiction est enregistrée dans SQLite (jeu « Data Live ») avec son
score de probabilité et, le cas échéant, le label réel lorsqu'il devient
disponible (suivi de performance).
"""
from __future__ import annotations

import os
import random
import subprocess
import sys
import threading
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import joblib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from flask import Flask, jsonify, render_template, request, send_from_directory  # noqa: E402

from app import db as database  # noqa: E402
from app.validation import validate_transaction  # noqa: E402
from src.data.generate_data import generate_synthetic_transactions  # noqa: E402
from src.drift.monitor import run_drift_check  # noqa: E402
from src.utils.helpers import (  # noqa: E402
    FEATURE_ORDER,
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
    load_config,
    load_json,
    utc_now_iso,
)

MODEL_PATH = PROJECT_ROOT / "models" / "model_final.joblib"


class ModelService:
    """Charge le modèle final (joblib) et permet son rechargement après CD."""

    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()
        self._artifact: dict | None = None

    def load(self) -> dict | None:
        artifact = joblib.load(self.path)
        with self._lock:
            self._artifact = artifact
        return artifact

    @property
    def artifact(self) -> dict | None:
        with self._lock:
            return self._artifact

    @property
    def loaded(self) -> bool:
        return self.artifact is not None

    @property
    def version(self) -> str | None:
        art = self.artifact
        return art["metadata"]["model_version"] if art else None

    def predict(self, features: dict) -> tuple[int, float, float]:
        """Retourne (prédiction 0/1, probabilité de fraude, seuil appliqué)."""
        art = self.artifact
        if art is None:
            raise RuntimeError("Modèle non chargé.")
        frame = pd.DataFrame([features])[FEATURE_ORDER]
        X = art["preprocessor"].transform(frame)
        proba = float(art["model"].predict_proba(X)[0, 1])
        threshold = float(art["threshold"])
        return int(proba >= threshold), proba, threshold


def create_app(db_path: str | None = None) -> Flask:
    cfg = load_config()
    app = Flask(__name__)
    app.config["cfg"] = cfg

    resolved_db = db_path or os.environ.get("FRAUD_DB_PATH") \
        or str(PROJECT_ROOT / cfg["app"]["db_path"])
    app.config["db_path"] = resolved_db
    database.init_db(resolved_db)

    service = ModelService(MODEL_PATH)
    try:
        service.load()
        print(f"[app] Modèle chargé : version {service.version}")
    except FileNotFoundError:
        print("[app] Aucun modèle entraîné trouvé — lancez scripts/run_pipeline.py")

    # ------------------------------------------------------------------
    # Santé & métadonnées
    # ------------------------------------------------------------------
    @app.get("/health")
    def health():
        return jsonify({
            "status": "ok",
            "model_loaded": service.loaded,
            "model_version": service.version,
            "time": utc_now_iso(),
        })

    @app.get("/api/model/info")
    def model_info():
        art = service.artifact
        if not art:
            return jsonify({"error": "Modèle non chargé"}), 503
        return jsonify({
            "model_version": service.version,
            "algorithm": art["metadata"].get("algorithm"),
            "threshold": art["metadata"].get("threshold"),
            "numeric_features": NUMERIC_FEATURES,
            "categorical_features": CATEGORICAL_FEATURES,
        })

    # ------------------------------------------------------------------
    # Prédiction (JSON — utilisée par le dashboard Next.js)
    # ------------------------------------------------------------------
    @app.post("/api/predict")
    def api_predict():
        if not service.loaded:
            return jsonify({"error": "Modèle non chargé. Entraînez le modèle d'abord."}), 503
        data = request.get_json(silent=True) or {}
        clean, errors = validate_transaction(data)
        if clean is None:
            return jsonify({"error": "Entrées invalides", "details": errors}), 400
        prediction, proba, threshold = service.predict(clean)
        row_id = database.save_prediction(
            resolved_db, clean, prediction, proba, service.version or "unknown"
        )
        return jsonify({
            "prediction": prediction,
            "label": "Frauduleuse" if prediction == 1 else "Légitime",
            "fraud_probability": round(proba, 4),
            "threshold": threshold,
            "model_version": service.version,
            "saved_id": row_id,
        })

    # ------------------------------------------------------------------
    # Interface HTML
    # ------------------------------------------------------------------
    @app.get("/")
    def index():
        return render_template("index.html", result=None, errors=None,
                               model_version=service.version,
                               categories=["grocery", "restaurant", "fuel",
                                           "online_shopping", "travel",
                                           "electronics", "entertainment", "other"],
                               types=["contactless", "chip", "online", "manual"])

    @app.post("/predict")
    def html_predict():
        form = {k: v for k, v in request.form.items()}
        clean, errors = validate_transaction(form)
        if clean is None or not service.loaded:
            return render_template(
                "index.html", result=None,
                errors=errors or ["Modèle non chargé — exécutez le pipeline."],
                model_version=service.version,
                categories=["grocery", "restaurant", "fuel", "online_shopping",
                            "travel", "electronics", "entertainment", "other"],
                types=["contactless", "chip", "online", "manual"],
            ), 400
        prediction, proba, threshold = service.predict(clean)
        database.save_prediction(
            resolved_db, clean, prediction, proba, service.version or "unknown"
        )
        return render_template(
            "index.html",
            result={
                "prediction": prediction,
                "label": "Frauduleuse" if prediction == 1 else "Légitime",
                "fraud_probability": round(proba * 100, 1),
                "threshold": threshold,
            },
            errors=None,
            model_version=service.version,
            categories=["grocery", "restaurant", "fuel", "online_shopping",
                        "travel", "electronics", "entertainment", "other"],
            types=["contactless", "chip", "online", "manual"],
        )

    # ------------------------------------------------------------------
    # Simulation de trafic de production (jeu « Data Live »)
    # ------------------------------------------------------------------
    @app.post("/api/simulate/live")
    def api_simulate():
        if not service.loaded:
            return jsonify({"error": "Modèle non chargé."}), 503
        data = request.get_json(silent=True) or {}
        n = int(data.get("n", 300))
        n = max(1, min(n, 5000))
        drift = bool(data.get("drift", False))
        drift_level = float(data.get("drift_level", 1.0))
        fraud_ratio = float(data.get("fraud_ratio", 0.10 if drift else 0.05))

        frame = generate_synthetic_transactions(
            n_samples=n, fraud_ratio=fraud_ratio,
            seed=random.randint(0, 2**31 - 1),
            drift=drift, drift_level=drift_level,
        )
        art = service.artifact
        X = art["preprocessor"].transform(frame[FEATURE_ORDER])
        probas = art["model"].predict_proba(X)[:, 1]
        preds = (probas >= art["threshold"]).astype(int)

        for i in range(n):
            database.save_prediction(
                resolved_db,
                {k: (float(frame[k].iloc[i]) if k in NUMERIC_FEATURES
                     else str(frame[k].iloc[i])) for k in FEATURE_ORDER},
                int(preds[i]),
                float(probas[i]),
                service.version or "unknown",
                true_label=int(frame["is_fraud"].iloc[i]),
            )
        return jsonify({
            "inserted": int(n),
            "drift": drift,
            "fraud_predicted": int(preds.sum()),
            "model_version": service.version,
        })

    # ------------------------------------------------------------------
    # Suivi & drift
    # ------------------------------------------------------------------
    @app.get("/api/live/stats")
    def api_live_stats():
        stats = database.get_stats(resolved_db)
        stats["model_version"] = service.version
        return jsonify(stats)

    @app.get("/api/live/performance")
    def api_live_performance():
        labeled = database.get_labeled_predictions(resolved_db)
        if not labeled:
            return jsonify({"n_labeled": 0, "message": "Aucun label réel disponible."})
        y_pred = [p for p, _ in labeled]
        y_true = [t for _, t in labeled]
        from sklearn.metrics import f1_score, precision_score, recall_score
        tn, fp, fn, tp = __import__("sklearn.metrics", fromlist=["confusion_matrix"]) \
            .confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
        return jsonify({
            "n_labeled": len(labeled),
            "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
            "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
            "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
            "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        })

    @app.post("/api/drift/check")
    def api_drift_check():
        try:
            report = run_drift_check(Path(resolved_db), cfg)
            return jsonify(report)
        except FileNotFoundError:
            return jsonify({"error": "Statistiques de référence absentes — "
                                     "exécutez le pipeline d'entraînement."}), 503

    # ------------------------------------------------------------------
    # Boucle CD : relance d'une itération du pipeline
    # ------------------------------------------------------------------
    @app.post("/api/retrain")
    def api_retrain():
        registry_path = PROJECT_ROOT / "models" / "registry.json"
        iteration = 0
        if registry_path.exists():
            iteration = len(load_json(registry_path).get("iterations", []))
        seed = 1000 + iteration + 1
        try:
            proc = subprocess.run(
                [sys.executable, str(PROJECT_ROOT / "scripts" / "run_pipeline.py"),
                 "--seed", str(seed)],
                cwd=str(PROJECT_ROOT),
                capture_output=True,
                text=True,
                timeout=900,
            )
        except subprocess.TimeoutExpired:
            return jsonify({"error": "Ré-entraînement interrompu (timeout)."}), 500

        if proc.returncode != 0:
            tail = (proc.stdout + "\n" + proc.stderr)[-1500:]
            return jsonify({
                "error": "Le pipeline a échoué (baseline non atteinte ?).",
                "log_tail": tail,
            }), 500

        service.load()  # recharge la nouvelle version du modèle
        database.mark_last_drift_retrain(resolved_db)
        metrics = load_json(PROJECT_ROOT / "reports" / "metrics.json")
        return jsonify({
            "ok": True,
            "model_version": metrics["model_version"],
            "algorithm": metrics["best_model"],
            "validation_passed": metrics["baseline"]["passed"],
            "test": {
                "recall_fraud": metrics["test"]["recall_fraud"],
                "precision_fraud": metrics["test"]["precision_fraud"],
                "f1_fraud": metrics["test"]["f1_fraud"],
                "confusion_matrix": metrics["test"]["confusion_matrix"],
            },
            "log_tail": (proc.stdout)[-1200:],
        })

    @app.get("/favicon.ico")
    @app.get("/favicon.svg")
    def favicon():
        return send_from_directory(
            Path(__file__).resolve().parent / "static",
            "favicon.svg",
            mimetype="image/svg+xml",
        )

    @app.errorhandler(404)
    def not_found(_):
        return jsonify({"error": "Route inconnue"}), 404

    return app
