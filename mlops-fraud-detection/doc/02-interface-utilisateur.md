# 02 — Interface utilisateur & guide d'utilisation

> **Objectif de ce document** : apprendre à *utiliser* l'application, écran par
> écran et endpoint par endpoint. Aucune connaissance du code n'est nécessaire.

L'application propose **deux interfaces complémentaires** :

| Interface | URL locale | Rôle |
|---|---|---|
| **Interface Flask** (l'application de prédiction) | `http://localhost:5000` | Saisir une transaction, obtenir un verdict, alimenter la base Data Live |
| **Tableau de bord** (dashboard de supervision) | racine de l'application Next.js | Visualiser métriques, pipeline CI/CD, prédiction live, drift et boucle CD |

---

## 1. Démarrer l'interface Flask

```bash
# Prérequis : environnement virtuel activé + modèle entraîné
$ pip install -r requirements.txt
$ python scripts/run_pipeline.py     # à faire une seule fois (crée models/model_final.joblib)
$ python app/flask_app.py            # ou : make app
 * Running on http://0.0.0.0:5000
```

> 💡 Variables d'environnement utiles : `PORT` (défaut `5000`) et
> `FRAUD_DB_PATH` (chemin de la base SQLite, défaut `db/fraud_app.db`).
> Si aucun modèle n'est présent, l'interface démarre quand même et l'affiche
> indique « modèle non chargé » — lancez alors le pipeline.

---

## 2. Le formulaire de transaction (`GET /`)

Ouvrez `http://localhost:5000`. L'en-tête rappelle la **version du modèle
chargé** (ex. `v1.3`). Le formulaire comporte **12 champs**, tous obligatoires :

### Variables numériques (10)

| Champ | Libellé à l'écran | Bornes acceptées | Signification |
|---|---|---|---|
| `amount` | Montant (€) | 0.5 – 30 000 | Montant de la transaction |
| `hour` | Heure locale (0–23) | 0 – 23 | Heure de la transaction |
| `time_since_last_tx` | Temps depuis la dernière transaction (min) | 0.5 – 30 000 | Écart depuis la transaction précédente |
| `distance_from_home` | Distance du domicile (km) | 0 – 800 | Distance entre le lieu de la transaction et le domicile |
| `ratio_amount_median` | Ratio montant / médiane client | 0 – 80 | Montant rapporté à la médiane habituelle du client |
| `nb_tx_24h` | Nb. transactions 24 h | 0 – 200 | Nombre de transactions des dernières 24 h |
| `nb_tx_7d` | Nb. transactions 7 j | 0 – 500 | Nombre de transactions des 7 derniers jours |
| `account_age_days` | Ancienneté du compte (jours) | 1 – 25 000 | Ancienneté du compte |
| `avg_amount_30d` | Montant moyen 30 j (€) | 0 – 10 000 | Panier moyen du client sur 30 jours |
| `location_risk_score` | Score de risque de localisation (0–1) | 0 – 1 | Risque géographique (pays à risque, zones connues…) |

### Variables catégorielles (2)

| Champ | Valeurs acceptées |
|---|---|
| `merchant_category` | `grocery`, `restaurant`, `fuel`, `online_shopping`, `travel`, `electronics`, `entertainment`, `other` |
| `transaction_type` | `contactless`, `chip`, `online`, `manual` |

### Soumettre et lire le résultat

1. Remplissez le formulaire (des valeurs d'exemple sont pré-remplies) ;
2. Cliquez sur **« Analyser la transaction »** (bouton → `POST /predict`) ;
3. Le résultat s'affiche en haut de page :

   - ✅ bandeau **vert** « Transaction LÉGITIME » ;
   - ⚠️ bandeau **rouge** « Transaction FRAUDULEUSE » ;
   - sous le badge, une **jauge** matérialise la probabilité de fraude (en %) ;
   - la ligne « seuil de décision » rappelle la probabilité à partir de
     laquelle le modèle bascule (ex. `0.20` — ce seuil est appris
     automatiquement, cf. doc 04).

### En cas d'erreur de saisie

Toute valeur manquante, non numérique, hors bornes ou catégorie inconnue
renvoie un encadré orange listant **chaque erreur en clair**, ex. :

> *« amount » doit être compris entre 0.5 et 30000.* ·
> *« transaction_type » invalide. Valeurs acceptées : ['chip', 'contactless', 'manual', 'online'].*

La validation est implémentée dans `app/validation.py` et s'applique aussi à
l'API JSON (réponse HTTP **400** avec les mêmes messages).

---

## 3. Scénarios d'essai recommandés

**A. Transaction légitime typique** (verdict attendu : ✅)

| amount | hour | type | distance | nb_tx_24h | ratio | … |
|---|---|---|---|---|---|---|
| 42.90 | 13 | contactless | 2.0 | 3 | 1.1 | valeurs « calmes » |

**B. Transaction frauduleuse typique** (verdict attendu : ⚠️)

| amount | hour | type | distance | nb_tx_24h | ratio | merchant |
|---|---|---|---|---|---|---|
| 2 450 | 3 | online | 420 | 11 | 18.0 | online_shopping |

Profil frauduleux : gros montant + paiement en ligne + heure nocturne +
grande distance + rafales de transactions + ratio anormal.

---

## 4. L'API JSON (pour l'intégration / les tests)

Toutes les routes sont définies dans `app/__init__.py · create_app()`.

### `GET /health` — état du service
```bash
$ curl http://localhost:5000/health
{"status":"ok","model_loaded":true,"model_version":"v1.3","time":"…"}
```

### `POST /api/predict` — prédiction JSON
```bash
$ curl -X POST http://localhost:5000/api/predict \
  -H "Content-Type: application/json" \
  -d '{"amount":2450,"hour":3,"time_since_last_tx":2.5,
       "distance_from_home":420,"ratio_amount_median":18,
       "nb_tx_24h":11,"nb_tx_7d":38,"account_age_days":95,
       "avg_amount_30d":38.5,"location_risk_score":0.91,
       "merchant_category":"online_shopping","transaction_type":"online"}'

{"prediction":1,"label":"Frauduleuse","fraud_probability":0.9731,
 "threshold":0.2,"model_version":"v1.3","saved_id":42}
```
Entrée invalide → **HTTP 400** `{"error":"Entrées invalides","details":[…]}`.

### `POST /api/simulate/live` — injecter du trafic simulé
Simule `n` transactions de production (avec labels réels connus) et les
enregistre — idéal pour remplir la base Data Live et tester le monitoring.
```bash
$ curl -X POST http://localhost:5000/api/simulate/live \
  -H "Content-Type: application/json" -d '{"n":300}'
$ curl -X POST http://localhost:5000/api/simulate/live \
  -H "Content-Type: application/json" -d '{"n":300,"drift":true,"drift_level":1.0}'
```

### `GET /api/live/stats` — statistiques de la base
### `GET /api/live/performance` — rappel/précision/F1 réels (labels confirmés)
### `POST /api/drift/check` — analyse de drift des requêtes live
### `POST /api/retrain` — relance une itération du pipeline (boucle CD)

Chaque prédiction (formulaire **ou** API) est enregistrée en SQLite avec
son score et sa version de modèle : c'est le jeu « Data Live » exploité par
le monitoring.

---

## 5. Le tableau de bord (dashboard de supervision)

Le dépôt inclut une application Next.js qui **proxyfie** l'API Flask
(`src/app/api/flask/[...path]/route.ts` → `http://127.0.0.1:5000`). Elle
s'ouvre sur 5 onglets :

| Onglet | Ce que vous y voyez | Actions possibles |
|---|---|---|
| **Vue d'ensemble** | État du modèle, cycle de vie illustré (données → entraînement → évaluation → déploiement → monitoring), métriques clés | — |
| **Modèle & Métriques** | Chiffres de validation/test, matrice de confusion interactive, comparaison RF vs XGBoost, importance des variables, figures PNG du rapport CML | — |
| **Pipeline CI/CD** | Les étapes du pipeline, extraits du `report.md`, historique des itérations (`registry.json`) | — |
| **Prédiction live** | Formulaire équivalent à celui de Flask, appel de `/api/predict`, verdict + score + seuil | Prédire |
| **Drift & CD** | Statistiques Data Live, lancement de simulations de trafic (`/api/simulate/live`), analyse de drift variable par variable (PSI/TV + statut), suivi de performance sur labels réels | Simuler du trafic, Analyser le drift, Ré-entraîner (`/api/retrain`) |

Un badge dans l'en-tête indique en permanence la **version du modèle**, le
**statut de la baseline** (« validée » / « non validée ») et les métriques de
test ; le bouton **Actualiser** recharge les artefacts.

> 💡 Dans l'environnement de démonstration intégré (sandbox), accédez au
> tableau de bord via le **panneau d'aperçu** (bouton « Ouvrir dans un
> nouvel onglet » disponible au-dessus du panneau). Le mini-service Flask
> doit être démarré (`mini-services/fraud-api`, port 5000) pour que les
> onglets « Prédiction live » et « Drift & CD » répondent.

---

## 6. Exécuter via Docker (même interface, port 5000)

```bash
$ docker build -t fraud-detector:latest .
$ docker run --rm -p 5000:5000 -v fraud-db:/data fraud-detector:latest
$ curl http://localhost:5000/health      # smoke test
```

Le conteneur embarque le modèle validé, expose la même interface et
persiste la base Data Live dans le volume `fraud-db`. Le `HEALTHCHECK`
interroge `/health` toutes les 30 s.

---

## 7. Résumé visuel du parcours utilisateur

```
 Utilisateur                  Application Flask                  Base SQLite
      │                              │                              │
      │  formulaire (12 champs)      │                              │
      ├─────────────────────────────►│  validate_transaction()      │
      │                              ├─────────────── 400 si invalide
      │                              │  ModelService.predict()      │
      │                              │  proba ≥ seuil ? 0/1         │
      │   ✅ Légitime / ⚠️ Frauduleuse│                              │
      │◄─────────────────────────────┤  save_prediction()           │
      │   + probabilité + seuil      ├─────────────────────────────►│
      │                              │                              │
      │  (plus tard) monitoring      │  drift_check / performance   │
      │◄─────────────────────────────┤◄─────────────────────────────┤
```

---

**Pour aller plus loin** → [03-fonctionnalites.md](03-fonctionnalites.md)
· [05-dictionnaire-code.md](05-dictionnaire-code.md)
