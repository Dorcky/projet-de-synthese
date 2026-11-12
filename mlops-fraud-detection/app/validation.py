"""Validation des entrées utilisateur avant tout appel au modèle."""
from __future__ import annotations

from src.utils.helpers import MERCHANT_CATEGORIES, TRANSACTION_TYPES

# (type, min, max) — bornes métier réalistes
NUMERIC_RULES: dict[str, tuple[type, float, float]] = {
    "amount": (float, 0.5, 30000),
    "hour": (int, 0, 23),
    "time_since_last_tx": (float, 0.5, 30000),
    "distance_from_home": (float, 0.0, 800),
    "ratio_amount_median": (float, 0.0, 80.0),
    "nb_tx_24h": (int, 0, 200),
    "nb_tx_7d": (int, 0, 500),
    "account_age_days": (int, 1, 25000),
    "avg_amount_30d": (float, 0.0, 10000),
    "location_risk_score": (float, 0.0, 1.0),
}
CATEGORICAL_RULES: dict[str, set[str]] = {
    "merchant_category": set(MERCHANT_CATEGORIES),
    "transaction_type": set(TRANSACTION_TYPES),
}


def validate_transaction(data: dict) -> tuple[dict | None, list[str]]:
    """Vérifie présence, type et bornes de chaque variable attendue.

    Returns
    -------
    (clean, errors) : dictionnaire typé si valide, sinon liste d'erreurs.
    """
    errors: list[str] = []
    clean: dict = {}

    for field, (py_type, lo, hi) in NUMERIC_RULES.items():
        raw = data.get(field)
        if raw is None or raw == "":
            errors.append(f"Champ requis manquant : « {field} ».")
            continue
        try:
            value = py_type(float(raw))
        except (TypeError, ValueError):
            errors.append(f"« {field} » doit être un nombre.")
            continue
        if not (lo <= value <= hi):
            errors.append(f"« {field} » doit être compris entre {lo} et {hi}.")
            continue
        clean[field] = value

    for field, allowed in CATEGORICAL_RULES.items():
        raw = data.get(field)
        if raw is None or raw == "":
            errors.append(f"Champ requis manquant : « {field} ».")
            continue
        if str(raw) not in allowed:
            errors.append(
                f"« {field} » invalide. Valeurs acceptées : {sorted(allowed)}."
            )
            continue
        clean[field] = str(raw)

    return (clean if not errors else None), errors
