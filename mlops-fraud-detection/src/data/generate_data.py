"""Génération de données synthétiques de transactions bancaires.

Deux sources possibles (cf. section 3 du cahier des charges) :
1. Jeu public Kaggle « Credit Card Fraud Detection » (chargement CSV) ;
2. Génération synthétique déséquilibrée (implémentée ici de façon
   semi-réaliste : variables comportementales conditionnées à la classe).

Le générateur produit des distributions différentes pour les transactions
légitimes et frauduleuses (montants, horaires, géolocalisation, rafales,
ancienneté du compte, canal de paiement...), puis applique un **bruit
d'étiquette contrôlé** : une fraction des fraudes imite parfaitement un
comportement légitime (fraudes « discrètes » indétectables) et une fraction
des légitimes présente un profil suspect (voyages, gros achats). Cela
reproduit le plafond de performance réaliste d'un vrai système de fraude.

Un mode `drift=True` simule la dérive des données en production (hausse des
montants, bascule vers le e-commerce, horaires décalés, rafales...).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.utils.helpers import (
    FEATURE_ORDER,
    MERCHANT_CATEGORIES,
    TARGET,
    TRANSACTION_TYPES,
)

# Probabilités des modalités, par classe
MERCHANT_PROBS_LEGIT = np.array([0.25, 0.16, 0.12, 0.16, 0.05, 0.06, 0.10, 0.10])
MERCHANT_PROBS_FRAUD = np.array([0.08, 0.08, 0.03, 0.42, 0.09, 0.20, 0.06, 0.04])
TYPE_PROBS_LEGIT = np.array([0.33, 0.30, 0.27, 0.10])
TYPE_PROBS_FRAUD = np.array([0.14, 0.12, 0.62, 0.12])

# Bruit d'étiquette : plafond de détectabilité réaliste
NOISE_FRAUD_DISCRETE = 0.06   # fraudes indétectables (profil 100 % légitime)
NOISE_LEGIT_SUSPECT = 0.0016   # légitimes au profil suspect (fausses alertes)


def _wrap24(values: np.ndarray) -> np.ndarray:
    """Ramène des heures dans [0, 23]."""
    return np.mod(np.round(values), 24).astype(int)


def _mix_probs(base: np.ndarray, target_idx: int, weight: float) -> np.ndarray:
    """Déplace la masse de probabilité vers une catégorie (simulation de dérive)."""
    mixed = (1.0 - weight) * base
    mixed[target_idx] += weight
    return mixed / mixed.sum()


def _sample_legit(n: int, rng: np.random.Generator) -> dict:
    """Tire n transactions légitimes (profils comportementaux normaux)."""
    hour = _wrap24(rng.normal(13.5, 4.5, n))
    night = rng.random(n) < 0.15                       # achats nocturnes occasionnels
    hour[night] = _wrap24(rng.normal(2.0, 2.5, night.sum()))

    amount = rng.lognormal(3.1, 0.85, n)               # médiane ≈ 22 €
    big = rng.random(n) < 0.08                         # gros achats inhabituels
    amount[big] *= rng.uniform(4.0, 10.0, big.sum())
    amount = np.clip(amount, 0.5, 15000)

    distance = rng.exponential(6.0, n)                 # km du domicile
    far = rng.random(n) < 0.06                         # déplacements, vacances
    distance[far] = rng.uniform(50, 300, far.sum())

    ratio = rng.gamma(2.0, 0.55, n)                    # ≈ montant habituel
    unusual = rng.random(n) < 0.08                     # dépenses exceptionnelles
    ratio[unusual] = rng.uniform(3.0, 8.0, unusual.sum())
    nb24 = rng.poisson(5, n)
    nb7 = nb24 + rng.poisson(18, n)
    age = np.clip(rng.gamma(2.2, 1000, n), 1, 20000)
    tsl = rng.lognormal(5.2, 1.0, n)                   # minutes
    avg30 = np.clip(rng.lognormal(3.3, 0.5, n), 1, 8000)
    risk = np.clip(rng.beta(2.0, 9.0, n) + (distance > 50) * 0.10, 0, 1)

    merchant = rng.choice(MERCHANT_CATEGORIES, n, p=MERCHANT_PROBS_LEGIT)
    ttype = rng.choice(TRANSACTION_TYPES, n, p=TYPE_PROBS_LEGIT)
    return {
        "amount": amount, "time_since_last_tx": tsl,
        "distance_from_home": distance, "ratio_amount_median": ratio,
        "nb_tx_24h": nb24, "nb_tx_7d": nb7, "account_age_days": age,
        "avg_amount_30d": avg30, "hour": hour, "location_risk_score": np.round(risk, 4),
        "merchant_category": merchant, "transaction_type": ttype,
    }


def _sample_fraud(n: int, rng: np.random.Generator) -> dict:
    """Tire n transactions frauduleuses (signaux comportementaux nets)."""
    hour = _wrap24(rng.normal(2.8, 3.0, n))            # activité nocturne
    day = rng.random(n) < 0.18
    hour[day] = _wrap24(rng.normal(14.0, 3.0, day.sum()))

    amount = rng.lognormal(4.4, 0.9, n)
    stealth = rng.random(n) < 0.25                     # petits montants « tests »
    amount[stealth] = rng.lognormal(2.8, 0.6, stealth.sum())
    amount = np.clip(amount, 0.5, 15000)

    distance = rng.exponential(70.0, n)                # géolocalisations atypiques
    ratio = rng.gamma(3.5, 2.6, n)                     # montants anormaux
    nb24 = rng.poisson(13, n)                          # rafales de transactions
    nb7 = nb24 + rng.poisson(30, n)
    age = np.clip(rng.gamma(1.3, 240, n), 1, 20000)    # comptes récents
    tsl = rng.lognormal(3.4, 1.0, n)
    avg30 = np.clip(rng.lognormal(3.8, 0.6, n), 1, 8000)
    risk = np.clip(rng.beta(6.0, 2.2, n), 0, 1)

    merchant = rng.choice(MERCHANT_CATEGORIES, n, p=MERCHANT_PROBS_FRAUD)
    ttype = rng.choice(TRANSACTION_TYPES, n, p=TYPE_PROBS_FRAUD)
    return {
        "amount": amount, "time_since_last_tx": tsl,
        "distance_from_home": distance, "ratio_amount_median": ratio,
        "nb_tx_24h": nb24, "nb_tx_7d": nb7, "account_age_days": age,
        "avg_amount_30d": avg30, "hour": hour, "location_risk_score": np.round(risk, 4),
        "merchant_category": merchant, "transaction_type": ttype,
    }


def _apply_drift(features: dict, n: int, k: float, rng: np.random.Generator) -> None:
    """Transforme les distributions in place (dérive de production simulée)."""
    f = features
    f["amount"] = np.clip(f["amount"] * (1 + 0.5 * k), 0.5, 30000)
    f["distance_from_home"] = np.clip(f["distance_from_home"] * (1 + 0.8 * k), 0, 800)
    f["hour"] = _wrap24(f["hour"].astype(float) + 2.0 * k)
    f["time_since_last_tx"] = f["time_since_last_tx"] * (1 - 0.3 * k)
    f["location_risk_score"] = np.clip(f["location_risk_score"] + 0.10 * k, 0, 1)
    f["ratio_amount_median"] = f["ratio_amount_median"] * (1 + 0.5 * k)
    f["nb_tx_24h"] = rng.poisson(np.asarray(f["nb_tx_24h"], float) * (1 + 0.4 * k) + 0.5)
    online_idx = MERCHANT_CATEGORIES.index("online_shopping")
    f["merchant_category"] = rng.choice(
        MERCHANT_CATEGORIES, n,
        p=_mix_probs(MERCHANT_PROBS_LEGIT, online_idx, 0.45 * k),
    )
    type_online = TRANSACTION_TYPES.index("online")
    f["transaction_type"] = rng.choice(
        TRANSACTION_TYPES, n,
        p=_mix_probs(TYPE_PROBS_LEGIT, type_online, 0.45 * k),
    )


def generate_synthetic_transactions(
    n_samples: int = 60000,
    fraud_ratio: float = 0.007,
    seed: int = 42,
    drift: bool = False,
    drift_level: float = 0.0,
) -> pd.DataFrame:
    """Génère un DataFrame de transactions avec la cible `is_fraud`.

    Parameters
    ----------
    n_samples : nombre total de transactions.
    fraud_ratio : proportion de fraudes (fort déséquilibre attendu).
    seed : graine aléatoire (reproductibilité).
    drift : applique des transformations de dérive (Data Drift simulé).
    drift_level : intensité de la dérive (0 = aucune, 1 = forte).
    """
    rng = np.random.default_rng(seed)
    n_fraud = int(round(n_samples * fraud_ratio))
    n_legit = n_samples - n_fraud
    k = float(drift_level) if drift else 0.0

    # Profils principaux
    legit = _sample_legit(n_legit, rng)
    fraud = _sample_fraud(n_fraud, rng)

    # Bruit d'étiquette : fraudes indétectables + légitimes suspectes
    n_discrete = int(round(n_fraud * NOISE_FRAUD_DISCRETE))
    n_suspect = int(round(n_legit * NOISE_LEGIT_SUSPECT))
    if n_discrete > 0:
        noise_f = _sample_legit(n_discrete, rng)
        for col in noise_f:
            fraud[col] = np.concatenate([fraud[col], noise_f[col]])
    if n_suspect > 0:
        noise_l = _sample_fraud(n_suspect, rng)
        for col in noise_l:
            legit[col] = np.concatenate([legit[col], noise_l[col]])

    # Dérive de production (les deux classes suivent les nouveaux usages)
    if k > 0:
        _apply_drift(legit, len(legit["amount"]), k, rng)
        _apply_drift(fraud, len(fraud["amount"]), k, rng)

    df_legit = pd.DataFrame({**legit, TARGET: np.zeros(len(legit["amount"]), dtype=int)})
    df_fraud = pd.DataFrame({**fraud, TARGET: np.ones(len(fraud["amount"]), dtype=int)})

    df = pd.concat([df_legit, df_fraud], ignore_index=True)
    df = df.sample(frac=1.0, random_state=seed).reset_index(drop=True)  # mélange
    return df[FEATURE_ORDER + [TARGET]]


def load_kaggle_creditcard(csv_path: str) -> pd.DataFrame:
    """Charge le jeu public Kaggle « Credit Card Fraud Detection ».

    Le fichier attendu contient les colonnes Time, V1..V28, Amount, Class.
    La cible `Class` est renommée `is_fraud` ; les variables V sont
    conservées telles quelles (cf. `config.features`).
    """
    df = pd.read_csv(csv_path)
    if "Class" not in df.columns:
        raise ValueError("Le CSV Kaggle doit contenir la colonne 'Class'.")
    df = df.rename(columns={"Class": TARGET})
    return df


def generate_dataset(cfg: dict, seed: int | None = None, drift: bool = False,
                     drift_level: float = 0.0) -> pd.DataFrame:
    """Point d'entrée unique : Kaggle si configuré, sinon génération synthétique."""
    kaggle_csv = cfg["data"].get("kaggle_csv")
    if kaggle_csv:
        return load_kaggle_creditcard(str(kaggle_csv))
    return generate_synthetic_transactions(
        n_samples=int(cfg["data"]["n_samples"]),
        fraud_ratio=float(cfg["data"]["fraud_ratio"]),
        seed=int(seed if seed is not None else cfg["data"]["random_state"]),
        drift=drift,
        drift_level=drift_level,
    )


if __name__ == "__main__":
    from src.utils.helpers import load_config, save_json, utc_now_iso

    cfg = load_config()
    df = generate_dataset(cfg)
    out = __import__("pathlib").Path(cfg["paths"]["data_raw"])
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    meta = {
        "generated_at": utc_now_iso(),
        "n_samples": len(df),
        "n_fraud": int(df[TARGET].sum()),
        "fraud_rate": float(df[TARGET].mean()),
    }
    save_json(meta, "data/raw/generation_metadata.json")
    print(f"Données générées : {out} ({len(df):,} lignes, "
          f"{meta['n_fraud']} fraudes, taux {meta['fraud_rate']:.3%})")
