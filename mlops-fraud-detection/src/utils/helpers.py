"""Utilitaires partagés : constantes, chemins, entrées/sorties JSON/YAML."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import yaml

# Racine du projet (dossier contenant config/, src/, app/, ...)
PROJECT_ROOT = Path(__file__).resolve().parents[2]

NUMERIC_FEATURES = [
    "amount",
    "time_since_last_tx",
    "distance_from_home",
    "ratio_amount_median",
    "nb_tx_24h",
    "nb_tx_7d",
    "account_age_days",
    "avg_amount_30d",
    "hour",
    "location_risk_score",
]
CATEGORICAL_FEATURES = ["merchant_category", "transaction_type"]
FEATURE_ORDER = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET = "is_fraud"

MERCHANT_CATEGORIES = [
    "grocery",
    "restaurant",
    "fuel",
    "online_shopping",
    "travel",
    "electronics",
    "entertainment",
    "other",
]
TRANSACTION_TYPES = ["contactless", "chip", "online", "manual"]

FEATURE_LABELS_FR = {
    "amount": "Montant (€)",
    "time_since_last_tx": "Temps depuis la dernière transaction (min)",
    "distance_from_home": "Distance du domicile (km)",
    "ratio_amount_median": "Ratio montant / médiane client",
    "nb_tx_24h": "Nb. transactions 24 h",
    "nb_tx_7d": "Nb. transactions 7 j",
    "account_age_days": "Ancienneté du compte (jours)",
    "avg_amount_30d": "Montant moyen 30 j (€)",
    "hour": "Heure locale (0–23)",
    "location_risk_score": "Score de risque de localisation (0–1)",
    "merchant_category": "Catégorie du marchand",
    "transaction_type": "Type de transaction",
}


def utc_now_iso() -> str:
    """Horodatage ISO-8601 UTC."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_config() -> dict:
    """Charge config/config.yaml."""
    with open(PROJECT_ROOT / "config" / "config.yaml", "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def ensure_dirs(cfg: dict) -> None:
    """Crée les répertoires de travail déclarés dans la configuration."""
    for key in ("data_processed", "models_dir", "reports_dir"):
        (PROJECT_ROOT / cfg["paths"][key]).mkdir(parents=True, exist_ok=True)
    (PROJECT_ROOT / "data" / "raw").mkdir(parents=True, exist_ok=True)
    (PROJECT_ROOT / "reports" / "figures").mkdir(parents=True, exist_ok=True)
    (PROJECT_ROOT / "db").mkdir(parents=True, exist_ok=True)


def save_json(data: dict, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)


def load_json(path: str | Path) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def next_model_version(models_dir: str | Path) -> tuple[str, int]:
    """Incrémente le registre des modèles et retourne (version, itération).

    Le registre `registry.json` conserve l'historique des itérations du
    pipeline (utile pour la boucle CD : dérive => ré-entraînement).
    """
    models_dir = Path(models_dir)
    registry_path = models_dir / "registry.json"
    if registry_path.exists():
        registry = load_json(registry_path)
    else:
        registry = {"iterations": []}
    iteration = len(registry["iterations"]) + 1
    version = f"v1.{iteration}"
    return version, iteration


def append_registry(models_dir: str | Path, entry: dict) -> None:
    models_dir = Path(models_dir)
    registry_path = models_dir / "registry.json"
    registry = load_json(registry_path) if registry_path.exists() else {"iterations": []}
    registry["iterations"].append(entry)
    save_json(registry, registry_path)


def p(*parts: str) -> Path:
    """Chemin absolu relatif à la racine du projet."""
    return PROJECT_ROOT.joinpath(*parts)
