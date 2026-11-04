# 04 — Méthodologie d'entraînement des modèles

> **Objectif de ce document** : expliquer *pourquoi* et *comment* les modèles
> sont entraînés, du choix des données jusqu'à la validation finale — la
> méthodologie suit strictement le cahier des charges : recall prioritaire,
> F1 > 0.80, précision suffisante, matrice de confusion obligatoire.

---

## 1. Formulation du problème

**Classification binaire supervisée** : à partir de 12 variables
comportementales d'une transaction, prédire `is_fraud`
(0 = légitime, 1 = fraude).

La difficulté centrale est le **déséquilibre des classes** : ~0,7 % de
fraudes. Deux conséquences méthodologiques :

1. **L'accuracy est bannie comme critère de décision** (99,3 % en prédisant
   tout « légitime ») ;
2. **Les erreurs n'ont pas le même coût** : un faux négatif (fraude ratée)
   coûte bien plus qu'un faux positif (transaction légitime à débloquer).
   La méthodologie optimise donc le **rappel de la classe fraude** en
   contrainte dure, et le **F1** comme objectif.

## 2. Les données

### 2.1 Source par défaut : génération synthétique semi-réaliste
`src/data/generate_data.py · generate_synthetic_transactions()`

Plutôt qu'un échantillon aléatoire artificiel (trop facile), le générateur
produit des **distributions conditionnées à la classe** sur 10 variables
numériques + 2 catégorielles :

| Variable | Transactions légitimes | Transactions frauduleuses |
|---|---|---|
| `amount` | log-normale, médiane ≈ 22 € | montants élevés |
| `hour` | journée (~13 h 30), quelques achats nocturnes | concentration nocturne |
| `distance_from_home` | faible | longue distance |
| `ratio_amount_median` | ≈ 1 | fortement supérieur à 1 |
| `nb_tx_24h` / `nb_tx_7d` | rythme normal | **rafales** |
| `account_age_days` | comptes anciens | comptes récents |
| `location_risk_score` | bas | élevé |
| `merchant_category` | grocery/restaurant dominants | `online_shopping`, `electronics` |
| `transaction_type` | contactless/chip | **`online` dominant** |

Un **bruit d'étiquette contrôlé** reproduit le plafond de détectabilité d'un
vrai système : 6 % des fraudes imitent parfaitement un comportement légitime
(indétectables) et une petite fraction des légitimes présente un profil
suspect. Le modèle ne peut donc pas atteindre 100 % — comme en réalité.

### 2.2 Source alternative : jeu public Kaggle
`generate_data.py · load_kaggle_creditcard()` — renseigner
`config/config.yaml → data.kaggle_csv`. Les 28 variables PCA (V1…V28) sont
alors utilisées comme variables numériques.

### 2.3 Mode « drift » pour les tests de production
`generate_data.py · _apply_drift()` : hausse des montants, bascule vers le
e-commerce, horaires décalés, rafales — sert à la simulation de trafic
(`POST /api/simulate/live`) et aux tests de la détection de dérive.

## 3. Préparation des données — `src/data/prepare_data.py`

1. **Nettoyage** (`clean_dataframe`) : typage, suppression des valeurs
   manquantes, troncature des valeurs aberrantes aux bornes métier.
2. **Split stratifié 70 / 15 / 15** (`train_test_split(...,
   stratify=y)`, deux passes) :

   | Jeu | Rôle | Part |
   |---|---|---|
   | **Entraînement** | Apprentissage des paramètres du modèle | 70 % |
   | **Validation** | Recherche du seuil de décision + sélection du meilleur modèle | 15 % |
   | **Test** | Évaluation finale — **jamais utilisé avant la fin** | 15 % |

   La stratification garantit le **même taux de fraude** dans les trois jeux
   : indispensable avec 0,7 % de positifs (sinon un jeu pourrait ne contenir
   que quelques fraudes). La seed est fixée (`data.random_state: 42`,
   surchargeable par `--seed`) → résultats reproductibles.
3. **Prétraitement** (`build_preprocessor`) : un `ColumnTransformer` ajusté
   **uniquement sur le train** (anti-fuite de données) :
   - numériques → `StandardScaler` ;
   - catégorielles → `OneHotEncoder(handle_unknown="ignore")`.

   Il est sérialisé (`models/preprocessor.joblib`) et **réutilisé tel quel
   en production** par l'API Flask — même transformation qu'à l'entraînement.

## 4. Gestion du déséquilibre

| Technique | Statut | Justification |
|---|---|---|
| **Pondération des classes** | ✅ retenue | `class_weight="balanced"` (RF) et `scale_pos_weight = n_négatifs / n_positifs` (XGBoost) : la fonction de coût surexpose les fraudes sans modifier les données |
| **Seuil de décision optimisé** | ✅ retenue | le levier le plus efficace : cf. § 6 |
| SMOTE / sur-échantillonnage | ⛔ écarté | risque de sur-apprentissage sur des points synthétisés, coût de calcul, la pondération suffit ici |
| Sous-échantillonnage | ⛔ écarté | jetterait ~99 % de l'information de la classe majoritaire |

## 5. Les modèles candidats — `src/models/train.py`

`build_models()` instancie les deux modèles décrits dans
`config/config.yaml → models` :

| Hyperparamètre | Random Forest | XGBoost |
|---|---|---|
| Nombre d'arbres / boosting | 300 | 350 |
| Profondeur | non limitée | 5 |
| Régularisation | `min_samples_leaf=2` | `learning_rate=0.1`, `subsample=0.9`, `colsample_bytree=0.9` |
| Gestion déséquilibre | `class_weight="balanced"` | `scale_pos_weight` calculé |
| Déterminisme | `random_state=42`, `n_jobs=-1` | idem, `tree_method="hist"` |

`train_models()` entraîne les deux sur le jeu d'entraînement ;
`select_best_model()` retient le meilleur **F1 de validation** (les deux
sont conservés dans `metrics.json → models_compared` pour la traçabilité).

## 6. Le point clé : seuil de décision optimal — `optimize_threshold()`

Un classifieur produit une **probabilité** ; la décision 0/1 exige un
**seuil**. Le seuil par défaut 0.5 est inadapté aux classes déséquilibrées.

La méthode du projet :

1. Calculer les probabilités sur le **jeu de validation** ;
2. Balayer la grille **0.05 → 0.95 par pas de 0.005** (`config.yaml → threshold`) ;
3. Pour chaque seuil, calculer rappel, précision et F1 de la classe fraude ;
4. Retenir le seuil qui **maximise le F1 sous contrainte
   `recall ≥ threshold.recall_target` (0.85)** ;
5. **Fallback** : si aucun seuil ne satisfait la contrainte, retenir celui
   qui maximise le rappel (le pipeline échouera de toute façon au gate —
   comportement vérifié par `tests/test_model.py ·
   test_optimize_threshold_fallback_maximizes_recall`).

> **Effet concret** : sur l'itération courante, le seuil optimal est
> **0.20** — on accepte de « soupçonner » dès 20 % de probabilité de fraude,
> ce qui pousse le rappel au-dessus de 92 % tout en gardant une précision
> exploitable (> 77 %).

## 7. Évaluation finale — `src/models/evaluate.py`

Le jeu de **test** (jamais vu ni à l'entraînement, ni pendant la recherche
du seuil) fournit les chiffres officiels via `evaluate_model()` :

- **Rappel / précision / F1 pour chaque classe** + F1 macro ;
- **Matrice de confusion** TN / FP / FN / TP (`plot_confusion_matrix`) ;
- **ROC-AUC** et **PR-AUC (average precision)** — `plot_roc_pr_curves` ;
- **Importance des variables** (`aggregate_feature_importance` agrège les
  importances one-hot par variable d'origine → `plot_feature_importance`) ;
- **Taux de fraude prédit** (référence du contrôle de dérive des
  prédictions).

`build_reference_stats()` archive en parallèle les **statistiques de
référence** du train (`models/reference_stats.json` : quantiles et
histogrammes par variable) — la base de comparaison du Data Drift.

## 8. Le gate de baseline — `src/models/validate.py`

`check_baseline()` compare les métriques de test aux seuils de
`config/config.yaml → baseline` :

```
recall_fraud   ≥ 0.85   ┐
f1_fraud       ≥ 0.80   ├─ un seul échec ⇒ le pipeline se termine en erreur
precision_fraud ≥ 0.55  ┘   (aucun packaging, aucun déploiement)
```

- Le gate est exécuté **deux fois** : à la fin du pipeline
  (`run_pipeline.py`) et comme étape CI dédiée (`python -m
  src.models.validate`) ;
- le job Docker du workflow CI déclare `needs: train-evaluate` ⇒
  **l'image ne peut pas exister sans modèle validé** ;
- le comportement est testé : `tests/test_model.py · test_baseline_*`.

## 9. Résultats de l'itération courante (v1.3)

Chiffres réels issus de `reports/metrics.json` (60 120 transactions,
0,74 % de fraudes, seuil appris 0.20) :

| Modèle | Seuil (validation) | Rappel val | Précision val | F1 val | ROC-AUC |
|---|---|---|---|---|---|
| **Random Forest** ✅ retenu | 0.20 | 0.925 | 0.805 | **0.861** | 0.955 |
| XGBoost | 0.28 | 0.910 | 0.803 | 0.853 | 0.950 |

**Performance sur le test (Random Forest)** :

| Indicateur | Valeur | Baseline | Verdict |
|---|---|---|---|
| Rappel fraude | **93.9 %** | ≥ 85 % | ✅ |
| Précision fraude | **77.5 %** | ≥ 55 % | ✅ |
| F1 fraude | **84.9 %** | ≥ 80 % | ✅ |
| ROC-AUC | 0.970 | — | — |

Matrice de confusion (9 018 transactions de test, 66 fraudes) :

|  | Prédit légitime | Prédit fraude |
|---|---|---|
| **Réel légitime** | TN = 8 934 | FP = 18 |
| **Réel fraude** | **FN = 4** ⚠️ | TP = 62 |

Lecture : **4 fraudes seulement échappent** au modèle (sur 66) ; 18
transactions légitimes sont signalées à tort (~0,2 % des légitimes) — un
arbitrage cohérent avec la priorité « rappel d'abord ».

## 10. Reproductibilité & traçabilité

- **Seed unique** (`42` par défaut, `--seed` en CLI) → données, split,
  forêts et boosting déterministes ;
- **`models/metadata.json`** : version (`v1.x`), date UTC, algorithme,
  hyperparamètres, seuil, métriques complètes, baseline et verdict ;
- **`models/registry.json`** : une entrée par itération — l'historique
  complet est visible dans l'onglet « Pipeline CI/CD » du dashboard ;
- **`reports/report.md` + figures** : rapport CML versionné/publié à chaque
  exécution.

## 11. Ré-entraînement (boucle CD)

**Déclencheurs** :
1. **Data Drift** détecté (≥ 2 variables en dérive ou taux de fraude prédit
   dévié de > 50 %) — automatiquement via `cd-monitor.yml`, ou manuellement
   via `POST /api/retrain` ;
2. **Dégradation de performance** sur labels réels
   (`scripts/monitor_performance.py`) ;
3. **Nouvelle itération volontaire** du développeur (`make pipeline`).

**Procédure** (toujours la même, quel que soit le déclencheur) :

```
nouveau seed = 1000 + itération
        │
        ▼
run_pipeline.py  (données → split → RF/XGB → seuil → test → gate baseline)
        │
        ├── échec gate ⇒ pipeline en erreur, l'ancien modèle reste en service
        │
        └── succès ⇒ nouveau model_final.joblib (v1.x+1) + registry
                     ⇒ rechargement à chaud dans l'API (ModelService.load())
                     ⇒ marquage de la base (drift_checks.retrain_triggered)
```

**Garantie** : un ré-entraînement ne peut jamais dégrader le service —
seule une version **repassant la baseline** est publiée et chargée.

## 12. Limites connues & pistes d'amélioration

| Limite | Amélioration possible |
|---|---|
| Données synthétiques par défaut (choix de la CI) | activer le jeu Kaggle (`data.kaggle_csv`) ou des données réelles anonymisées |
| Seuil optimisé sur une seule validation | validation croisée stratifiée k-fold pour le stabiliser |
| Recherche d'hyperparamètres fixée dans `config.yaml` | `RandomizedSearchCV` / Optuna dans la CI |
| Importance des variables d'impureté (RF) | SHAP pour des explications locales par transaction |
| Drift univarié (par variable) | compléter par une détection multivariée (domain classifier) |

---

**Pour aller plus loin** → [05-dictionnaire-code.md](05-dictionnaire-code.md)
· retour [README de la documentation](README.md)
