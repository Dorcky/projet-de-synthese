"""Préparation des données : nettoyage, séparation, encodage.

Étapes :
1. Chargement des données brutes (synthétiques ou Kaggle) ;
2. Nettoyage (doublons, valeurs manquantes, bornes raisonnables) ;
3. Séparation stratifiée entraînement (70 %) / validation (15 %) / test (15 %) ;
4. Prétraitement : standardisation des variables numériques et encodage
   one-hot des variables catégorielles (ajusté sur le train uniquement) ;
5. Sauvegarde des matrices et du préprocesseur (joblib).

Le déséquilibre des classes N'EST PAS corrigé par sur/ sous-échantillonnage
ici : il est traité par les poids de classes (`class_weight` / `scale_pos_weight`)
lors de l'entraînement, ce qui évite toute fuite de données du test.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.utils.helpers import (
    CATEGORICAL_FEATURES,
    FEATURE_ORDER,
    NUMERIC_FEATURES,
    TARGET,
    load_json,
    p,
    save_json,
)

CLIP_RULES = {
    "amount": (0.5, 30000),
    "distance_from_home": (0.0, 800),
    "ratio_amount_median": (0.0, 80.0),
    "time_since_last_tx": (0.5, 30000),
}


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Nettoyage minimal et traçable des données."""
    df = df.drop_duplicates(subset=FEATURE_ORDER + [TARGET]).copy()
    df = df.dropna(subset=FEATURE_ORDER + [TARGET])
    for col, (lo, hi) in CLIP_RULES.items():
        if col in df.columns:
            df[col] = df[col].clip(lo, hi)
    df["hour"] = df["hour"].astype(int).clip(0, 23)
    df["nb_tx_24h"] = df["nb_tx_24h"].astype(int).clip(0, 200)
    df["nb_tx_7d"] = df["nb_tx_7d"].astype(int).clip(0, 500)
    df["account_age_days"] = df["account_age_days"].astype(int).clip(1, 25000)
    return df.reset_index(drop=True)


def build_preprocessor() -> ColumnTransformer:
    """Pipeline de prétraitement ajusté sur le seul jeu d'entraînement."""
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                CATEGORICAL_FEATURES,
            ),
        ],
        remainder="drop",
        verbose_feature_names_out=True,
    )


def prepare_data(cfg: dict) -> dict:
    """Exécute la préparation complète et sauvegarde les artefacts.

    Returns
    -------
    dict : chemins + statistiques des jeux (tailles, taux de fraude...).
    """
    raw_path = p(cfg["paths"]["data_raw"])
    df = pd.read_csv(raw_path)
    df = clean_dataframe(df)

    X = df[FEATURE_ORDER]
    y = df[TARGET].astype(int)

    # 70 / 15 / 15 stratifié — le jeu de test reste isolé jusqu'à l'évaluation
    X_train, X_tmp, y_train, y_tmp = train_test_split(
        X, y,
        test_size=cfg["split"]["test_size"] + cfg["split"]["val_size"],
        random_state=cfg["data"]["random_state"],
        stratify=y,
    )
    val_share = cfg["split"]["val_size"] / (
        cfg["split"]["test_size"] + cfg["split"]["val_size"]
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_tmp, y_tmp,
        test_size=1 - val_share,
        random_state=cfg["data"]["random_state"],
        stratify=y_tmp,
    )

    preprocessor = build_preprocessor()
    X_train_t = preprocessor.fit_transform(X_train)
    X_val_t = preprocessor.transform(X_val)
    X_test_t = preprocessor.transform(X_test)
    feature_names = [str(name) for name in preprocessor.get_feature_names_out()]

    processed_dir = p(cfg["paths"]["data_processed"])
    processed_dir.mkdir(parents=True, exist_ok=True)
    np.save(processed_dir / "X_train.npy", X_train_t)
    np.save(processed_dir / "X_val.npy", X_val_t)
    np.save(processed_dir / "X_test.npy", X_test_t)
    np.save(processed_dir / "y_train.npy", y_train.to_numpy())
    np.save(processed_dir / "y_val.npy", y_val.to_numpy())
    np.save(processed_dir / "y_test.npy", y_test.to_numpy())

    from joblib import dump
    dump(preprocessor, p(cfg["paths"]["models_dir"], "preprocessor.joblib"))
    save_json({"feature_names": feature_names}, processed_dir / "feature_names.json")

    info = {
        "total_samples": int(len(df)),
        "total_fraud": int(y.sum()),
        "total_fraud_rate": float(y.mean()),
        "train_size": int(len(y_train)),
        "val_size": int(len(y_val)),
        "test_size": int(len(y_test)),
        "train_fraud": int(y_train.sum()),
        "val_fraud": int(y_val.sum()),
        "test_fraud": int(y_test.sum()),
        "train_fraud_rate": float(y_train.mean()),
        "test_fraud_rate": float(y_test.mean()),
        "n_features_encoded": int(X_train_t.shape[1]),
    }
    save_json(info, processed_dir / "split_info.json")
    print(
        f"[prepare] train={info['train_size']:,} val={info['val_size']:,} "
        f"test={info['test_size']:,} | fraude test={info['test_fraud']} "
        f"({info['test_fraud_rate']:.2%}) | variables encodées={info['n_features_encoded']}"
    )
    # Les splits bruts (DataFrame) sont retournés en mémoire pour construire
    # les statistiques de référence du drift — ils ne sont pas persistés.
    return {
        "info": info,
        "splits": {
            "X_train": X_train,
            "X_val": X_val,
            "X_test": X_test,
            "y_train": y_train.to_numpy(),
            "y_val": y_val.to_numpy(),
            "y_test": y_test.to_numpy(),
        },
    }


if __name__ == "__main__":
    from src.utils.helpers import load_config

    prepare_data(load_config())["info"]
