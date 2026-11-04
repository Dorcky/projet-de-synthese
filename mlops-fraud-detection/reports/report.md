# Rapport CML — Prédicteur de fraude sur cartes bancaires

**Version du modèle :** `v1.3` · **Algorithme :** RandomForest · **Date :** 2026-11-04

**Statut de validation :** ✅ **VALIDÉ** — la baseline est atteinte

## 1. Jeu de données

| Élément | Valeur |
|---|---|
| Transactions totales | 60,120 |
| Fraudes | 445 (0.74%) |
| Entraînement | 42,084 (312 fraudes) |
| Validation | 9,018 (67 fraudes) |
| Test (isolé) | 9,018 (66 fraudes) |
| Variables | 22 après encodage |

![Déséquilibre des classes](figures/class_distribution.png)

## 2. Comparaison à la baseline

| Métrique | Seuil minimum | Obtenu (test) | Statut |
|---|---|---|---|
| Rappel (classe fraude) | 0.85 | 0.9394 | ✅ |
| F1-score (classe fraude) | 0.80 | 0.8493 | ✅ |
| Précision (classe fraude) | 0.55 | 0.7750 | ✅ |

> Seuil de décision optimal retenu : **0.20** (recherche sur le jeu de validation : F1 maximisé sous contrainte de rappel).

## 3. Métriques de classification (jeu de test isolé)

| Métrique | Valeur |
|---|---|
| Rappel — fraude (classe 1) | 0.9394 |
| Précision — fraude (classe 1) | 0.7750 |
| F1-score — fraude (classe 1) | 0.8493 |
| F1-score — légitime (classe 0) | 0.9988 |
| F1 macro | 0.9240 |
| Exactitude (accuracy) | 0.9976 |
| ROC-AUC | 0.9701 |
| Average Precision (PR-AUC) | 0.6758 |

## 4. Matrice de confusion

- **Vrais négatifs (TN)** : 8,934
- **Faux positifs (FP)** : 18 — transactions légitimes bloquées
- **Faux négatifs (FN)** : 4 — **fraudes non détectées (erreur la plus coûteuse)**
- **Vrais positifs (TP)** : 62 — fraudes détectées

![Matrice de confusion](figures/confusion_matrix.png)

## 5. Importance des variables

| Variable | Importance |
|---|---|
| `nb_tx_7d` | 0.2367 |
| `location_risk_score` | 0.2284 |
| `nb_tx_24h` | 0.1296 |
| `ratio_amount_median` | 0.1294 |
| `account_age_days` | 0.0954 |
| `time_since_last_tx` | 0.0591 |
| `distance_from_home` | 0.0448 |
| `avg_amount_30d` | 0.0203 |
| `amount` | 0.0181 |
| `hour` | 0.0179 |

![Importance des variables](figures/feature_importance.png)

## 6. Courbes ROC et Précision-Rappel

![Courbes ROC et PR](figures/roc_pr_curves.png)

## 7. Comparaison des modèles entraînés (jeu de validation)

| Modèle | Rappel | Précision | F1 | ROC-AUC | Seuil | Sélectionné |
|---|---|---|---|---|---|---|
| RandomForest | 0.9254 | 0.8052 | 0.8611 | 0.9553 | 0.20 | ✅ |
| XGBoost | 0.9104 | 0.8026 | 0.8531 | 0.9505 | 0.28 |  |

## 8. Conclusion

Le modèle dépasse la baseline définie (rappel ≥ 0.85, F1 ≥ 0.80, précision ≥ 0.55). Il est **validé** : le pipeline poursuit vers l'enregistrement du modèle et le packaging Docker. En production, la dérive des données (PSI / KS) et les performances sur requêtes labellisées déclencheront une nouvelle itération si nécessaire.

---
_Rapport généré automatiquement par le pipeline (GitHub Actions + CML). Sources : `reports/metrics.json`._
