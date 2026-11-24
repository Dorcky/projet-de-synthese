# Démarrer proprement l'application la prochaine fois (Docker + UI + backend)

Voici la procédure complète, reproductible, à suivre la prochaine fois. Deux modes possibles : **Docker seul** (ce que vous voulez) ou **Docker + Flask local** en parallèle.

---

## Prérequis (une seule fois, déjà fait chez vous)

- Image `fraud-detector:latest` buildée ✅
- Volume `fraud-db` créé ✅
- Fichiers `models/model_final.joblib`, `preprocessor.joblib`, `metadata.json`, `reference_stats.json` présents ✅

Rien à refaire **sauf** si vous modifiez le code (`src/`, `app/`, `models/`, `requirements.txt`) → dans ce cas rebuild.

---

## Démarrage propre — Docker uniquement

### 1. Ouvrir un terminal PowerShell

```powershell
cd F:\projet-de-synthese\mlops-fraud-detection
```

### 2. Vérifier que le port 5002 est libre

```powershell
netstat -ano | findstr :5002
```

- **Aucun résultat** → port libre, on continue.
- **Un résultat** → port occupé, choisissez un autre port (5003, 5010…) et adaptez `-p XXXX:5000` ci-dessous.

### 3. Arrêter un éventuel ancien conteneur fraud-detector

```powershell
docker ps --filter "name=fraud-detector" --format "{{.Names}}"
```

Si un conteneur apparaît :

```powershell
docker stop fraud-detector
```

(Si vous l'aviez lancé sans `--name`, il s'appelle `zealous_noether` ou autre nom aléatoire — utilisez `docker ps` pour le repérer et `docker stop <nom>`.)

### 4. Lancer le conteneur

```powershell
docker run -d --rm --name fraud-detector -p 5002:5000 -v fraud-db:/data -e FRAUD_DB_PATH=/data/fraud_app.db fraud-detector:latest
```

Détail des options :

- `-d` : détaché (tourne en arrière-plan)
- `--rm` : supprimé automatiquement à l'arrêt (l'image reste)
- `--name fraud-detector` : nom stable pour le retrouver
- `-p 5002:5000` : port hôte 5002 → port conteneur 5000 (Gunicorn)
- `-v fraud-db:/data` : volume nommé pour persister la SQLite
- `-e FRAUD_DB_PATH=/data/fraud_app.db` : indique à l'app où écrire la base
- `fraud-detector:latest` : l'image

### 5. Attendre que le conteneur soit healthy

```powershell
docker ps --filter "name=fraud-detector"
```

Attendez que la colonne STATUS affiche `Up X seconds (healthy)`. Si vous voyez `(health: starting)`, patientez 10–15 s.

### 6. Vérifier le backend

```powershell
curl.exe http://localhost:5002/health
```

Attendu :

```json
{"model_loaded":true,"model_version":"v1.4","status":"ok","time":"..."}
```

Si `model_loaded: false` → le modèle n'est pas dans l'image, il faut rebuild.

### 7. Accéder à l'UI

Ouvrez dans un navigateur :

```
http://localhost:5002
```

Vous verrez le **formulaire HTML** (12 champs pré-remplis). Cliquez sur « Analyser la transaction » → verdict Légitime/Frauduleuse + probabilité.

> ⚠️ Le formulaire HTML de Flask (`templates/index.html`) est l'**UI backend** du projet MLOps. Le **dashboard Next.js** (celui de `F:\projet-de-synthese\src\app`) est un projet séparé qui consomme l'API Flask — voir section suivante.

### 8. Vérifier la persistance de la DB

```powershell
curl.exe http://localhost:5002/api/live/stats
```

Si vous aviez déjà fait des prédictions avant de stopper, `total` doit reprendre où vous l'aviez laissé (grâce au volume `fraud-db`). Si c'est la première fois sur ce volume, `total: 0`.

### 9. Tester une prédiction API (optionnel)

```powershell
$body = @{
  amount=120.5; hour=14; time_since_last_tx=3.5; distance_from_home=3.2
  ratio_amount_median=1.1; nb_tx_24h=1; nb_tx_7d=4; account_age_days=800
  avg_amount_30d=110.0; location_risk_score=0.2
  merchant_category="grocery"; transaction_type="chip"
} | ConvertTo-Json

Invoke-RestMethod -Uri http://localhost:5002/api/predict -Method POST -ContentType "application/json" -Body $body
```

Réponse attendue : `fraud_probability: 0.0099`, `label: Légitime`, `saved_id: N`.

Puis `curl.exe http://localhost:5002/api/live/stats` → `total` a augmenté de 1.

---

## Accéder au dashboard Next.js (UI séparée)

Le projet `F:\projet-de-synthese` (à la racine) est un **dashboard Next.js** qui consomme l'API Flask. D'après son arborescence, il a des routes proxy :

- `src/app/api/flask/[...path]/route.ts` → proxy vers Flask
- `src/app/api/metrics/route.ts`, `src/app/api/report/route.ts`, etc.

### Ce qu'il faut vérifier avant de démarrer Next.js

Le proxy `src/app/api/flask/[...path]/route.ts` doit pointer vers `http://localhost:5002` (ou 5001). Inspectez :

```powershell
type F:\projet-de-synthese\src\app\api\flask\[...path]\route.ts
```

Cherchez une URL du type `http://localhost:5000` ou `http://localhost:5001` ou `http://localhost:5002`. **Si c'est** `5000`**, le dashboard ne joindra pas Docker sur 5002** — il faudra soit changer le port dans le fichier, soit mapper Docker sur 5000 (impossible chez vous, port pris par PID 3080/Caddy).

Vérifiez aussi les routes `metrics`, `report`, `figure`, `workflow` — elles lisent probablement `mlops-fraud-detection/reports/*.json` et `reports/figures/*.png` en local.

### Démarrer Next.js

```powershell
cd F:\projet-de-synthese
# npm install          
npm run dev
```

Ouvrir `http://localhost:3000` → dashboard avec onglets (Overview, Pipeline, Drift, Predict, Metrics…).

Si les onglets Metrics/Report/Figure renvoient des 500, c'est que les chemins de fichiers dans `src/app/api/metrics/route.ts` ne pointent pas vers `mlops-fraud-detection/reports/`. À inspecter à ce moment-là.

---

## Démarrage "tout-en-un" — recommandation

Pour la démo complète (backend Flask + dashboard Next.js + Docker), je recommande **deux terminaux** :

**Terminal 1 — Docker (backend Flask + modèle + DB)**

```powershell
cd F:\projet-de-synthese\mlops-fraud-detection
docker run -d --rm --name fraud-detector -p 5002:5000 -v fraud-db:/data -e FRAUD_DB_PATH=/data/fraud_app.db fraud-detector:latest
```

**Terminal 2 — Next.js (dashboard UI)**

```powershell
cd F:\projet-de-synthese
npm run dev
```

Puis navigateur :

- Backend direct Flask : `http://localhost:5002`
- Dashboard Next.js : `http://localhost:3000` (qui proxy vers Flask sur 5002, **à condition** que le proxy pointe bien vers 5002)

Si le proxy Next.js pointe vers `5000`, deux choix :

- **A** (recommandé) : patcher `src/app/api/flask/[...path]/route.ts` pour cibler `http://localhost:5002` (une ligne à changer).
- **B** : démarrer Flask local sur 5001 (venv) et patcher vers 5001.

Voulez-vous que je vous prépare un script `run.py` idempotent qui inspecte `src/app/api/flask/[...path]/route.ts` et `src/app/api/{metrics,report,figure,workflow}/route.ts`, détecte les URLs et chemins, et vous propose (avec diff avant/après) les corrections si nécessaire ? Ça éviterait le tâtonnement.

---

## Résumé — la commande unique à retenir

```powershell
cd F:\projet-de-synthese\mlops-fraud-detection
docker run -d --rm --name fraud-detector -p 5002:5000 -v fraud-db:/data -e FRAUD_DB_PATH=/data/fraud_app.db fraud-detector:latest
```

Puis : `http://localhost:5002` pour l'UI Flask (formulaire + API).

Pour le dashboard Next.js, c'est un projet séparé qui a besoin que son proxy pointe vers le bon port — c'est le seul point à vérifier/patcher avant de lancer `npm run dev`.