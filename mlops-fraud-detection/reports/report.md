# Rapport CML — Prédicteur de fraude sur cartes bancaires

**Version du modèle :** `v1.4` · **Algorithme :** RandomForest · **Date :** 2026-11-19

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
| Rappel (classe fraude) | 0.85 | 0.9545 | ✅ |
| F1-score (classe fraude) | 0.80 | 0.8235 | ✅ |
| Précision (classe fraude) | 0.55 | 0.7241 | ✅ |

> Seuil de décision optimal retenu : **0.25** (recherche sur le jeu de validation : F1 maximisé sous contrainte de rappel).

## 3. Métriques de classification (jeu de test isolé)

| Métrique | Valeur |
|---|---|
| Rappel — fraude (classe 1) | 0.9545 |
| Précision — fraude (classe 1) | 0.7241 |
| F1-score — fraude (classe 1) | 0.8235 |
| F1-score — légitime (classe 0) | 0.9985 |
| F1 macro | 0.9110 |
| Exactitude (accuracy) | 0.9970 |
| ROC-AUC | 0.9724 |
| Average Precision (PR-AUC) | 0.7794 |

## 4. Matrice de confusion

- **Vrais négatifs (TN)** : 8,928
- **Faux positifs (FP)** : 24 — transactions légitimes bloquées
- **Faux négatifs (FN)** : 3 — **fraudes non détectées (erreur la plus coûteuse)**
- **Vrais positifs (TP)** : 63 — fraudes détectées

![Matrice de confusion](figures/confusion_matrix.png)

## 5. Importance des variables

| Variable | Importance |
|---|---|
| `location_risk_score` | 0.2543 |
| `nb_tx_7d` | 0.2172 |
| `ratio_amount_median` | 0.1303 |
| `nb_tx_24h` | 0.1222 |
| `account_age_days` | 0.0901 |
| `time_since_last_tx` | 0.0665 |
| `distance_from_home` | 0.0464 |
| `avg_amount_30d` | 0.0217 |
| `hour` | 0.0163 |
| `amount` | 0.0138 |

![Importance des variables](figures/feature_importance.png)

## 6. Courbes ROC et Précision-Rappel

![Courbes ROC et PR](figures/roc_pr_curves.png)

## 7. Comparaison des modèles entraînés (jeu de validation)

| Modèle | Rappel | Précision | F1 | ROC-AUC | Seuil | Sélectionné |
|---|---|---|---|---|---|---|
| RandomForest | 0.9104 | 0.8472 | 0.8777 | 0.9679 | 0.25 | ✅ |
| XGBoost | 0.9104 | 0.8356 | 0.8714 | 0.9570 | 0.09 |  |

## 8. Conclusion

Le modèle dépasse la baseline définie (rappel ≥ 0.85, F1 ≥ 0.80, précision ≥ 0.55). Il est **validé** : le pipeline poursuit vers l'enregistrement du modèle et le packaging Docker. En production, la dérive des données (PSI / KS) et les performances sur requêtes labellisées déclencheront une nouvelle itération si nécessaire.

---
_Rapport généré automatiquement par le pipeline (GitHub Actions + CML). Sources : `reports/metrics.json`._
