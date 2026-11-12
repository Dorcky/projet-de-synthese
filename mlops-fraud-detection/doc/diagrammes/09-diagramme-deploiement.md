# 09 — Diagramme de déploiement

> **Catégorie : conception UML** — montre **où et comment** les composants
> sont hébergés (nœuds, conteneurs, volumes, registres).

## Objectif

Décrire le déploiement de la solution : postes clients, serveur applicatif
avec son conteneur Docker, volume persistant de la base « Data Live », et
l'infrastructure GitHub (runners CI + registre GHCR).

## Diagramme

![Diagramme de déploiement](images/09-deploiement.png)

```mermaid
flowchart TB
    %% ============ NŒUD : POSTE CLIENT ============
    subgraph node_client["Nœud : poste client (navigateur)"]
        browser["Navigateur web<br>(UI Flask :5000 · dashboard :3000)"]
    end

    %% ============ NŒUD : SERVEUR APPLICATIF ============
    subgraph node_server["Nœud : serveur applicatif (Linux)"]
        subgraph container["Conteneur Docker « fraud-detector »"]
            direction TB
            gunicorn["Gunicorn<br>(2 workers, :5000)"]
            flaskapp["Application Flask<br>app.flask_app:app"]
            modelbundle["Modèle validé embarqué<br>model_final.joblib"]
            gunicorn --> flaskapp --> modelbundle
        end
        nextserver["Serveur Next.js :3000<br>dashboard + proxy /api/flask/*"]
        healthcheck["HEALTHCHECK<br>GET /health toutes les 30 s"]
    end

    %% ============ NŒUD : PERSISTANCE ============
    subgraph node_data["Nœud : volume persistant « /data »"]
        volume[("Volume Docker « fraud-db »<br>fraud_app.db (SQLite)")]
    end

    %% ============ NŒUD : GITHUB ============
    subgraph node_github["Nœud : GitHub"]
        actions["GitHub Actions<br>runner ubuntu-latest"]
        ghcr["GHCR — registre d'images<br>ghcr.io/&lt;repo&gt;:latest · :sha"]
    end

    %% ============ FLUX ============
    browser -- "HTTP" --> nextserver
    browser -- "HTTP :5000" --> gunicorn
    nextserver -- "proxy interne" --> gunicorn
    flaskapp -- "SQLite" --> volume
    actions -- "docker push (si baseline OK)" --> ghcr
    actions -- "smoke test /health" --> gunicorn

    classDef device fill:#F0FDFA,stroke:#0F766E,stroke-width:2px,color:#1E293B
    classDef appNode fill:#F8FAFC,stroke:#64748B,stroke-width:1.5px,color:#1E293B
    classDef dockerNode fill:#EFF6FF,stroke:#3B82F6,stroke-width:2px,color:#1E293B
    classDef dataNode fill:#FFF7ED,stroke:#D97706,stroke-width:1.5px,color:#1E293B
    classDef githubNode fill:#F5F3FF,stroke:#7C3AED,stroke-width:1.5px,color:#1E293B

    class browser device
    class nextserver,healthcheck appNode
    class gunicorn,flaskapp,modelbundle dockerNode
    class volume dataNode
    class actions,ghcr githubNode
```

## Lecture

- Le **conteneur Docker** embarque tout le runtime de prédiction : gunicorn,
  application Flask et modèle validé — l'image ne construite que si la
  baseline est atteinte (cf. `ci-cd.yml · needs: train-evaluate`) ;
- la base SQLite vit dans un **volume** (`fraud-db` → `/data`) : elle
  survit au cycle de vie du conteneur ;
- le **HEALTHCHECK** du conteneur sonde `/health` toutes les 30 s ;
- le **runner GitHub Actions** construit l'image, exécute le smoke test
  `/health`, puis publie sur **GHCR** (tags `latest` + sha) en cas de succès.

## Correspondance code

| Élément de déploiement | Implémentation |
|---|---|
| Conteneur + gunicorn + HEALTHCHECK | `Dockerfile` (`CMD`, `HEALTHCHECK`, user non root) |
| Volume `/data` (`FRAUD_DB_PATH`) | `Dockerfile` (`VOLUME`), `app/__init__.py · create_app()` |
| Proxy interne vers :5000 | `src/app/api/flask/[...path]/route.ts` |
| Runner CI + smoke test + GHCR | `.github/workflows/ci-cd.yml · docker-package` |
| Cron de monitoring CD | `.github/workflows/cd-monitor.yml` |
| Mini-service (sandbox de démonstration) | `mini-services/fraud-api/package.json` |
