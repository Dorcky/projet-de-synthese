from pathlib import Path

import mlflow
from mlflow.tracking import MlflowClient
import numpy as np
import pandas as pd

from src.drift.detect_drift import detect_drift, generate_evidently_report
from src.models.train import select_best_model, train_models
from src.utils.helpers import load_config


def test_generate_evidently_report_creates_html(tmp_path: Path):
    rng = np.random.default_rng(123)
    ref_stats = {
        "numeric": {
            "amount": {"sample": rng.normal(80.0, 20.0, size=60).tolist()},
            "age": {"sample": rng.normal(34.0, 9.0, size=60).tolist()},
        }
    }
    live_df = pd.DataFrame({
        "amount": rng.normal(110.0, 25.0, size=60),
        "age": rng.normal(35.0, 10.0, size=60),
    })
    out_html = tmp_path / "drift_report.html"
    generated = generate_evidently_report(ref_stats, live_df, output_html=out_html)

    assert generated == out_html
    assert out_html.exists()
    assert out_html.stat().st_size > 0


def test_detect_drift_without_samples_remains_non_blocking():
    cfg = load_config()["drift"]
    ref_stats = {
        "model_version": "test-v1",
        "numeric": {
            "amount": {
                "edges": [0.0, 50.0, 100.0, 500.0],
                "props": [0.3, 0.4, 0.3],
                "mean": 85.0,
                "sample": [],
            }
        },
        "categorical": {},
        "ref_predicted_fraud_rate": 0.02,
    }
    live_df = pd.DataFrame({"amount": [20.0, 60.0, 120.0, 40.0] * 10})
    preds = np.zeros(len(live_df), dtype=int)

    report = detect_drift(ref_stats, live_df, preds, cfg)
    assert "drifted" in report
    assert report["evidently_report_html"] is None


def test_train_models_registers_champion_alias(monkeypatch, tmp_path: Path):
    cfg = load_config()
    db_path = (tmp_path / "test_mlflow.db").resolve().as_posix()
    sqlite_uri = f"sqlite:///{db_path}"

    orig_set_uri = mlflow.set_tracking_uri
    monkeypatch.setattr(mlflow, "set_tracking_uri", lambda _uri: orig_set_uri(sqlite_uri))

    # --- BEST PRACTICE : Isolation totale des données de test (Dummy Data) ---
    import numpy as np
    dummy_processed_dir = tmp_path / "data" / "processed"
    dummy_processed_dir.mkdir(parents=True, exist_ok=True)
    
    # Création des 4 fichiers attendus par train_models (lignes 115-118 de train.py)
    np.save(dummy_processed_dir / "X_train.npy", np.random.rand(100, 10).astype(np.float32))
    np.save(dummy_processed_dir / "y_train.npy", np.random.randint(0, 2, 100).astype(np.int32))
    np.save(dummy_processed_dir / "X_val.npy", np.random.rand(20, 10).astype(np.float32))
    np.save(dummy_processed_dir / "y_val.npy", np.random.randint(0, 2, 20).astype(np.int32))
    
    # On force la configuration à utiliser ce dossier temporaire (clé exacte : paths -> data_processed)
    monkeypatch.setitem(cfg["paths"], "data_processed", str(dummy_processed_dir))
    # --------------------------------------------------------------------------

    _, results = train_models(cfg)
    best = select_best_model(results, cfg)

    orig_set_uri(sqlite_uri)
    client = MlflowClient()
    rm = client.get_registered_model("fraud-detection-model")
    assert rm.name == "fraud-detection-model"
    assert "champion" in rm.aliases
    assert best["name"] in {"RandomForest", "XGBoost"}
