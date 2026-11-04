# 01 — Présentation du projet : comment ça fonctionne ?

> **Objectif de ce document** : comprendre *pourquoi* le projet existe, *comment*
> il est organisé et *comment les pièces s'emboîtent*, de la donnée brute
> jusqu'à la boucle de ré-entraînement automatique.

---

## 1. Le projet en une phrase

Un **pipeline MLOps de bout en bout** qui détecte les transactions bancaires
frauduleuses : il *entraîne* un modèle de classification, *valide*
automatiquement ses performances contre une baseline stricte, *empaquette*
le modèle dans Docker, le *sert* via une interface Flask, *enregistre* chaque
requête en base locale, *surveille* la dérive des données (Data Drift) et
*relance* un nouveau cycle d'entraînement dès que le monde réel s'écarte
trop des données d'apprentissage.

## 2. Le problème métier : un déséquilibre extrême

Les fraudes représentent environ **0,7 %** des transactions (~1 fraude pour
140 transactions). Ce déséquilibre rend l'**accuracy inutilisable** :

> Un modèle qui répondrait « légitime » à *tout* atteindrait 99,3 % d'accuracy
> sans détecter **une seule** fraude.

Le projet se fonde donc sur des métriques **conditionnées à la classe
fraude**, avec une baseline non négociable :

| Métrique (classe fraude) | Rôle | Baseline |
|---|---|---|
| **Rappel (recall)** | Prioritaire — un faux négatif = une fraude non détectée | ≥ **0.85** |
| **F1-score** | Équilibre rappel / précision | ≥ **0.80** |
| **Précision** | Limiter les clients légitimes bloqués (fausses alertes) | ≥ **0.55** |
| **Matrice de confusion** | Analyse fine des FN / FP | — |

Si l'une de ces seuils n'est pas atteinte, **le pipeline échoue** et aucun
packaging/déploiement n'a lieu (`src/models/validate.py`).

## 3. Architecture générale

```
                ┌────────────────────────────────────────────────┐
                │          PHASE CI  (GitHub Actions + CML)      │
                │                                                │
 Données ───────►  génération / Kaggle  ──►  préparation        │
 synthétiques     (make_classification     (nettoyage, split   │
 déséquilibrées    ~0,7 % de fraudes)      stratifié 70/15/15) │
                        │                                         │
                        ▼                                         │
                 entraînement (RandomForest & XGBoost             │
                 en parallèle, poids de classes)                  │
                        │                                         │
                        ▼                                         │
                 recherche du seuil de décision optimal           │
                 (validation : F1 max sous rappel ≥ 0.85)         │
                        │                                         │
                        ▼                                         │
                 évaluation sur le TEST isolé                     │
                 (recall, precision, F1, matrice, AUC)            │
                        │                                         │
                        ▼                                         │
              ┌── baseline atteinte ? ──┐                          │
              │ NON                     │ OUI                      │
              ▼                         ▼                          │
        pipeline en échec        rapport CML (report.md)           │
        (aucun déploiement)      figures PNG publiées en           │
                                 commentaire PR/push               │
                                       │                           │
                                       ▼                           │
                          packaging Docker (modèle + Flask)        │
                          smoke test /health  →  publication GHCR  │
                └────────────────────┬───────────────────────────┘
                                     ▼
                ┌────────────────────────────────────────────────┐
                │          PHASE CD  (production)                │
                │                                                │
                │  Interface Flask  (formulaire + API JSON)      │
                │        │  chaque requête…                      │
                │        ▼                                       │
                │  SQLite « Data Live » : payload, prédiction,   │
                │  score de probabilité, label réel éventuel     │
                │        │                                       │
                │        ▼                                       │
                │  Monitoring périodique :                       │
                │   • Data Drift : PSI / KS / TV (entrées)       │
                │   • Dérive du taux de fraude prédit            │
                │   • Performance réelle sur labels confirmés    │
                │        │                                       │
                │   dérive / dégradation ?                       │
                │        └────► relance d'un nouveau cycle CI ───┘
                └────────────────────────────────────────────────┘
```

## 4. Les composants, un par un

### 4.1 Données — `src/data/`
Deux sources au choix via `config/config.yaml → data.kaggle_csv` :
1. **Génération synthétique** (par défaut) : `generate_data.py · generate_synthetic_transactions()`
   simule des comportements conditionnés à la classe — montant, heure,
   distance du domicile, ratio au montant habituel, rafales de transactions
   (24 h / 7 j), ancienneté du compte, score de risque de localisation,
   catégorie marchand, canal de paiement. Un **bruit d'étiquette contrôlé**
   (fraudes « discrètes », légitimes « suspectes ») reproduit le plafond de
   performance réaliste d'un vrai système. Un mode `drift=True` simule la
   dérive de production.
2. **Jeu public Kaggle** « Credit Card Fraud Detection » : `load_kaggle_creditcard()`.

### 4.2 Préparation — `src/data/prepare_data.py`
Nettoyage (bornes réalistes, valeurs aberrantes tronquées), **split
stratifié 70 / 15 / 15** (entraînement / validation / test — la stratification
garantit la même proportion de fraudes dans les trois jeux), puis
prétraitement colonne par colonne (`ColumnTransformer`) : standardisation des
10 variables numériques, one-hot encoding des 2 variables catégorielles.

### 4.3 Entraînement — `src/models/train.py`
Deux modèles candidats sont entraînés et **comparés** : Random Forest
(`class_weight="balanced"`) et XGBoost (`scale_pos_weight`). Le déséquilibre
est traité par pondération, puis un **seuil de décision optimal** est
recherché sur le jeu de validation : maximiser le F1 sous contrainte de
rappel ≥ 0.85. Le meilleur modèle est sélectionné sur le F1 de validation.

### 4.4 Évaluation & validation — `src/models/evaluate.py`, `validate.py`
Le jeu de **test, jamais vu pendant l'entraînement ni la recherche du seuil**,
donne les chiffres officiels : recall, precision, F1 par classe, matrice de
confusion, ROC-AUC, PR-AUC. `validate.py · check_baseline()` compare ces
chiffres aux seuils de la baseline et **fait échouer le pipeline** si l'un
d'eux manque — c'est le verrou de qualité du projet.

### 4.5 Rapport CML — `src/models/report.py`
Génère `reports/report.md` (matrice de confusion, métriques, importance des
variables) et quatre figures PNG dans `reports/figures/`. GitHub Actions
(CML) publie ce rapport en **commentaire** sur chaque push / pull request.

### 4.6 Application Flask — `app/`
- Formulaire HTML de saisie d'une transaction (`templates/index.html`) ;
- API JSON (`/api/predict`, `/health`, `/api/simulate/live`, `/api/live/stats`,
  `/api/live/performance`, `/api/drift/check`, `/api/retrain`) ;
- Validation stricte des entrées (`validation.py`) avant tout appel au modèle ;
- Service de modèle avec rechargement à chaud après ré-entraînement
  (`__init__.py · ModelService`).

### 4.7 Stockage « Data Live » — `app/db.py` (SQLite)
Chaque prédiction est écrite dans `db/fraud_app.db` : payload complet, score
de probabilité, version du modèle, label réel quand il devient disponible.
C'est le socle du monitoring : **sans historique de production, pas de
détection de dérive ni de mesure de performance réelle.**

### 4.8 Surveillance — `src/drift/`
- `detect_drift.py` : **PSI** (quantiles d'entraînement) + test de
  **Kolmogorov-Smirnov** pour les variables numériques, **distance totale de
  variation** pour les catégorielles, plus un contrôle de la **dérive du taux
  de fraude prédit** (variation relative > 50 %).
- `monitor.py` : collecte les requêtes live depuis SQLite et archive chaque
  analyse dans la table `drift_checks`.

Règle d'alerte globale : **≥ 2 variables en dérive** (PSI ≥ 0.20 ou TV ≥ 0.20)
**ou** taux de fraude prédit dévié de plus de 50 %.

### 4.9 Orchestration & CI/CD
- `scripts/run_pipeline.py` : enchaîne tout, de la génération des données à
  l'écriture des artefacts, en une commande ;
- `.github/workflows/ci-cd.yml` : tests → pipeline → gate baseline →
  artefacts → rapport CML → build Docker + smoke test → publication GHCR
  (uniquement si la baseline est atteinte) ;
- `.github/workflows/cd-monitor.yml` : cron quotidien → `scripts/check_drift.py`
  → si dérive (code de sortie 2) → `gh workflow run ci-cd.yml` = **nouveau
  cycle d'entraînement automatique** + alerte CML.

### 4.10 Packaging Docker — `Dockerfile`
Image `python:3.11-slim` contenant le modèle validé + l'API Flask, exécutée
par **gunicorn** avec un **utilisateur non root**, un **volume `/data`** pour
la base Data Live et un **HEALTHCHECK** sur `/health`.

## 5. Le cycle de vie MLOps complet (boucle fermée)

```
   ┌─────────────┐    push/PR     ┌──────────────┐   baseline OK   ┌──────────┐
   │ Développeur │ ──────────────►│  CI : tests  │ ──────────────► │  Docker  │
   └─────────────┘                │  + pipeline  │                 │  + API   │
                                  └──────────────┘                 └────┬─────┘
                                         ▲                              │
                                         │                              ▼
                                  ┌──────┴───────┐              ┌──────────────┐
                                  │ Ré-entraîne- │   dérive     │ Production   │
                                  │ ment (nouveau│ ◄────────────│ Flask+SQLite │
                                  │ cycle CI/CD) │  détectée    │ « Data Live» │
                                  └──────────────┘              └──────┬───────┘
                                                                       │
                                                                       ▼
                                                              ┌──────────────┐
                                                              │ Monitoring   │
                                                              │ drift + perf │
                                                              └──────────────┘
```

1. Un push déclenche la **CI** : tests, entraînement, évaluation, gate de baseline.
2. Modèle validé → **image Docker** construite, testée (smoke test `/health`),
   publiée sur GHCR.
3. En production, chaque transaction passe par l'**API Flask** et alimente la
   base **Data Live**.
4. Le **monitoring quotidien** compare les distributions live aux statistiques
   de référence (`models/reference_stats.json`).
5. Dérive significative ou performance dégradée → **nouveau cycle CI/CD**
   déclenché automatiquement (workflow_dispatch avec motif « drift »).
6. Le pipeline ne redéploie que si la nouvelle version **repasse la baseline**.
   L'application recharge le modèle à chaud (`ModelService.load()`).

## 6. Gouvernance des artefacts

Chaque itération est tracée et versionnée :

| Artefact | Emplacement | Contenu |
|---|---|---|
| Modèle final | `models/model_final.joblib` | dictionnaire : modèle + préprocesseur + seuil + métadonnées |
| Préprocesseur seul | `models/preprocessor.joblib` | `ColumnTransformer` ajusté sur le train |
| Métadonnées | `models/metadata.json` | version, date, algorithme, paramètres, métriques, baseline |
| Registre d'itérations | `models/registry.json` | historique de toutes les itérations (seed, métriques, motif) |
| Statistiques de référence | `models/reference_stats.json` | quantiles / histogrammes du train (base du PSI/KS/TV) |
| Rapport | `reports/report.md` + `metrics.json` + `figures/` | rapport CML, métriques machine-readable, 4 figures |
| Données préparées | `data/processed/` | `feature_names.json`, `split_info.json` |
| Base production | `db/fraud_app.db` | tables `predictions` et `drift_checks` |

## 7. Technologies

Python 3.11 · scikit-learn · XGBoost · pandas · Joblib · Flask · Gunicorn ·
SQLite · Docker · GitHub Actions · CML · pytest · matplotlib · PyYAML.

Un **tableau de bord Next.js** accompagne le dépôt (5 onglets : vue
d'ensemble, métriques, pipeline CI/CD, prédiction live, drift & CD) : il
s'appuie sur l'API Flask pour démontrer visuellement toute la boucle MLOps.

## 8. Critères de réussite du cahier des charges

- [x] Pipeline de bout en bout sans intervention manuelle
- [x] Entraînement + évaluation sur un jeu de test reproductible (seed fixe, stratifié)
- [x] Métriques comparées automatiquement à la baseline
- [x] Rapport CML (matrice de confusion, importance des variables, courbes ROC/PR)
- [x] Packaging Docker conditionné à la validation
- [x] Interface Flask avec prédiction exploitable (UI + API)
- [x] Requêtes de production enregistrées en base locale (SQLite)
- [x] Drift détecté et capable de déclencher une nouvelle itération

---

**Pour aller plus loin** → [02-interface-utilisateur.md](02-interface-utilisateur.md)
· [03-fonctionnalites.md](03-fonctionnalites.md)
· [04-methodologie-entrainement.md](04-methodologie-entrainement.md)
· [05-dictionnaire-code.md](05-dictionnaire-code.md)
