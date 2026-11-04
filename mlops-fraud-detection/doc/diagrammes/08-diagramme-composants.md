# 08 — Diagramme de composants

> **Catégorie : conception UML** — représente les différents **modules
> logiciels** et leurs dépendances.

## Objectif

Montrer les quatre grands blocs de la solution et les flux entre eux :
**Navigateur**, **Serveur Next.js (dashboard)**, **Service Flask (port
5000)**, **Couche données** et **CI/CD GitHub Actions**.

## Diagramme

![Diagramme de composants](images/08-composants.png)

```mermaid
flowchart LR
    %% ============ CLIENT ============
    subgraph client["Navigateur"]
        ui1["Interface Flask<br>(formulaire de transaction)"]
        ui2["Dashboard Next.js<br>(5 onglets de supervision)"]
    end

    %% ============ SERVICES ============
    subgraph flask["Service Flask (port 5000)"]
        routes["Routes API<br>/api/predict · /health ·<br>/api/simulate/live · /api/retrain"]
        valid["TransactionValidator<br>(app/validation.py)"]
        modelsvc["ModelService<br>(chargement joblib,<br>rechargement à chaud)"]
        driftapi["DriftMonitor<br>(src/drift/monitor.py)"]
    end

    subgraph nextjs["Serveur Next.js (port 3000)"]
        proxy["Proxy API<br>/api/flask/*"]
        artifactapi["Routes artefacts<br>/api/metrics · /api/report ·<br>/api/workflow · /api/figure"]
    end

    %% ============ DONNÉES ============
    subgraph data["Couche données"]
        sqlite[("SQLite « Data Live »<br>predictions · drift_checks")]
        artefacts[("Artefacts du modèle<br>model_final.joblib ·<br>preprocessor.joblib ·<br>reference_stats.json")]
        reports[("Rapports<br>metrics.json · report.md<br>figures PNG")]
    end

    %% ============ CI/CD ============
    subgraph cicd["CI/CD GitHub Actions"]
        pipeline["run_pipeline.py<br>(génération → entraînement →<br>évaluation → gate baseline)"]
        cml["Rapport CML<br>(commentaire PR/push)"]
        docker["Image Docker<br>(GHCR)"]
        cron["cd-monitor.yml<br>(cron drift)"]
    end

    %% ============ FLUX ============
    ui2 --> proxy
    proxy --> routes
    ui1 --> routes
    routes --> valid
    routes --> modelsvc
    routes --> driftapi
    modelsvc --> artefacts
    routes --> sqlite
    driftapi --> sqlite
    driftapi --> artefacts
    pipeline --> artefacts
    pipeline --> reports
    cml --> reports
    cron --> pipeline
    artifactapi --> reports
    docker --> routes

    classDef clientNode fill:#F0FDFA,stroke:#0F766E,stroke-width:2px,color:#1E293B
    classDef serviceNode fill:#F8FAFC,stroke:#64748B,stroke-width:1.5px,color:#1E293B
    classDef dataNode fill:#FFF7ED,stroke:#D97706,stroke-width:1.5px,color:#1E293B
    classDef cicdNode fill:#EFF6FF,stroke:#3B82F6,stroke-width:1.5px,color:#1E293B

    class ui1,ui2 clientNode
    class routes,valid,modelsvc,driftapi,proxy,artifactapi serviceNode
    class sqlite,artefacts,reports dataNode
    class pipeline,cml,docker,cron cicdNode
```

## Lecture

- **Interfaces fournies** : formulaire Flask (métier) et dashboard Next.js
  (supervision) — le dashboard **ne parle jamais directement à Flask** :
  tout passe par le proxy serveur `/api/flask/*` ;
- **Interfaces requises** : les artefacts joblib (produits par le pipeline,
  consommés par `ModelService` et le `DriftMonitor`) et la base SQLite ;
- la **CI/CD est un composant à part entière** : elle produit les artefacts
  et les rapports, et son cron peut relancer le pipeline.

## Correspondance code

| Composant | Implémentation |
|---|---|
| Interface Flask | `app/templates/index.html` |
| Dashboard (5 onglets) | `src/app/page.tsx`, `src/components/dashboard/*.tsx` |
| Proxy `/api/flask/*` | `src/app/api/flask/[...path]/route.ts` |
| Routes artefacts | `src/app/api/{metrics,report,workflow,figure}/route.ts` |
| Service Flask (port 5000) | `app/flask_app.py`, `mini-services/fraud-api/` |
| Couche données | `app/db.py`, `models/*.joblib`, `reports/` |
| CI/CD | `.github/workflows/{ci-cd,cd-monitor}.yml` |
