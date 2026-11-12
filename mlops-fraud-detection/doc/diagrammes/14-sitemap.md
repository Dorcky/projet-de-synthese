# 14 — Sitemap (arborescence de l'application)

> **Catégorie : conception UI/UX** — représente l'**organisation
> hiérarchique** des pages, écrans et endpoints.

## Objectif

Donner la **carte complète** de tout ce qui est accessible dans
l'application : les deux interfaces (Flask et dashboard), leurs écrans,
l'ensemble des endpoints API, et le répertoire de documentation.

## Diagramme

![Sitemap](images/14-sitemap.png)

```mermaid
flowchart TD
    root["Prédicteur de fraude CB"]
    root --> flaskUI["Application Flask<br>(port 5000)"]
    root --> dash["Dashboard Next.js<br>(port 3000)"]
    root --> docs["Documentation<br>(doc/)"]

    flaskUI --> fp1["/ — formulaire<br>de transaction"]
    flaskUI --> fp2["/predict — résultat<br>de l'analyse (POST)"]
    flaskUI --> fapi["API JSON"]

    fapi --> fapi1["/api/predict<br>prédiction (POST)"]
    fapi --> fapi2["/health<br>état du service"]
    fapi --> fapi3["/api/model/info<br>algorithme · seuil · variables"]
    fapi --> fapi4["/api/simulate/live<br>trafic simulé (POST)"]
    fapi --> fapi5["/api/live/stats<br>statistiques Data Live"]
    fapi --> fapi6["/api/live/performance<br>rappel · précision · F1 réels"]
    fapi --> fapi7["/api/drift/check<br>analyse de drift (POST)"]
    fapi --> fapi8["/api/retrain<br>relance du pipeline (POST)"]

    dash --> d1["Vue d'ensemble"]
    dash --> d2["Modèle & Métriques"]
    dash --> d3["Pipeline CI/CD"]
    dash --> d4["Prédiction live"]
    dash --> d5["Drift & CD"]

    docs --> do1["README — démarrage<br>pas à pas"]
    docs --> do2["01 à 05 — guides<br>projet · interface · fonctionnalités<br>méthodologie · dictionnaire"]
    docs --> do3["diagrammes/<br>14 diagrammes UML · BDD · UI"]

    classDef rootN fill:#F0FDFA,stroke:#0F766E,stroke-width:2.5px,color:#1E293B
    classDef sectionN fill:#F8FAFC,stroke:#64748B,stroke-width:2px,color:#1E293B
    classDef pageN fill:#FFFFFF,stroke:#94A3B8,stroke-width:1.5px,color:#1E293B
    classDef apiN fill:#FFF7ED,stroke:#D97706,stroke-width:1.5px,color:#1E293B

    class root rootN
    class flaskUI,dash,docs sectionN
    class fp1,fp2,d1,d2,d3,d4,d5,do1,do2,do3 pageN
    class fapi sectionN
    class fapi1,fapi2,fapi3,fapi4,fapi5,fapi6,fapi7,fapi8 apiN
```

## Tableau récapitulatif

| Branche | Élément | Accès | Description |
|---|---|---|---|
| **Flask** | `/` | navigateur | formulaire de saisie (12 champs) |
| | `/predict` | POST | analyse + affichage du verdict |
| | `/api/predict` | POST | prédiction JSON (400 si invalide) |
| | `/health` | GET | état du service + version du modèle |
| | `/api/model/info` | GET | algorithme, seuil, variables attendues |
| | `/api/simulate/live` | POST | injection de trafic simulé (normal/dérivé) |
| | `/api/live/stats` | GET | statistiques de la base Data Live |
| | `/api/live/performance` | GET | rappel/précision/F1 sur labels réels |
| | `/api/drift/check` | POST | analyse PSI/KS/TV des requêtes live |
| | `/api/retrain` | POST | relance du pipeline + rechargement |
| **Dashboard** | Onglet Vue d'ensemble | navigateur | cycle de vie + métriques clés |
| | Onglet Modèle & Métriques | | matrice, comparaison, figures CML |
| | Onglet Pipeline CI/CD | | étapes + registre des itérations |
| | Onglet Prédiction live | | formulaire connecté à l'API Flask |
| | Onglet Drift & CD | | simulation, analyse, ré-entraînement |
| **Docs** | `README.md` | dépôt | démarrage pas à pas |
| | `doc/01…05` | dépôt | guides (projet, interface, fonctionnalités, méthodologie, dictionnaire) |
| | `doc/diagrammes/` | dépôt | ce répertoire (14 diagrammes) |

## Correspondance code

| Branche | Implémentation |
|---|---|
| Écrans Flask | `app/templates/index.html`, `app/__init__.py` |
| Endpoints API | `app/__init__.py · create_app()` |
| Dashboard + onglets | `src/app/page.tsx`, `src/components/dashboard/` |
| Proxy dashboard → Flask | `src/app/api/flask/[...path]/route.ts` |
| Documentation | `README.md`, `doc/`, `doc/diagrammes/` |
