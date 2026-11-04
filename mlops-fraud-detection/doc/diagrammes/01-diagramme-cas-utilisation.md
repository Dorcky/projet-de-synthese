# 01 — Diagramme de cas d'utilisation (Use Case)

> **Catégorie : analyse des besoins** — présente les **acteurs** et les
> **fonctionnalités** auxquelles ils peuvent accéder.

## Objectif

Identifier *qui* utilise le Prédicteur de fraude et *ce que chaque acteur
peut faire*, pour cadrer le périmètre fonctionnel de l'application.

## Acteurs

| Acteur | Type | Interagit avec |
|---|---|---|
| **Opérateur anti-fraude** | humain (métier) | formulaire Flask, verdicts, simulation de trafic |
| **Analyste / Data scientist** | humain | métriques, rapport CML, drift, ré-entraînement |
| **Développeur** | humain | pipeline d'entraînement, métriques |
| **GitHub Actions (CI/CD)** | système | pipeline complet, gate de baseline, Docker |
| **Monitoring CD (cron)** | système | drift check quotidien, relance automatique |

## Diagramme

![Diagramme de cas d'utilisation](images/01-use-case.png)

```mermaid
flowchart LR
    %% ================= ACTEURS =================
    op["Opérateur anti-fraude<br>(interface Flask)"]
    analyst["Analyste /<br>Data scientist"]
    dev["Développeur"]
    ci["GitHub Actions<br>(pipeline CI/CD)"]
    cron["Monitoring CD<br>(cron quotidien)"]

    %% ================= SYSTÈME =================
    subgraph system["Prédicteur de fraude sur cartes bancaires"]
        uc1(["Analyser une transaction<br>(formulaire ou API)"])
        uc2(["Consulter le verdict<br>et le score de probabilité"])
        uc3(["Simuler un trafic<br>de production"])
        uc4(["Consulter métriques, matrice<br>de confusion, rapport CML"])
        uc5(["Surveiller le Data Drift<br>(PSI / KS / TV)"])
        uc6(["Relancer un cycle<br>d'entraînement (CD)"])
        uc7(["Entraîner et évaluer<br>le modèle"])
        uc8(["Empaqueter et publier<br>l'image Docker"])
        uc9(["Valider les entrées<br>utilisateur"])
        uc10(["Journaliser la prédiction<br>(base Data Live)"])
        uc11(["Contrôler la baseline<br>(recall, F1, précision)"])
    end

    %% ================= LIENS =================
    op --> uc1
    uc1 --> uc2
    op --> uc3
    analyst --> uc4
    analyst --> uc5
    analyst --> uc6
    dev --> uc7
    dev --> uc4
    ci --> uc7
    ci --> uc11
    ci --> uc8
    cron --> uc5
    cron --> uc6
    uc1 -. «include» .-> uc9
    uc1 -. «include» .-> uc10
    uc7 -. «include» .-> uc11
```

## Lecture

- Les **relations pleines** relient un acteur à ses cas d'utilisation ;
- les **flèches pointillées « include »** représentent les comportements
  systématiquement exécutés : toute analyse **inclut** la validation des
  entrées (`app/validation.py`) et la journalisation en base
  (`app/db.py · save_prediction`) ; tout entraînement **inclut** le contrôle
  de baseline (`src/models/validate.py · check_baseline`) ;
- le **Verdict + score** est la sortie directe du cas « Analyser une
  transaction » (cas d'utilisation de consultation).

## Correspondance code

| Cas d'utilisation | Implémentation |
|---|---|
| Analyser une transaction | `app/__init__.py · html_predict()` et `api_predict()` |
| Simuler un trafic | `app/__init__.py · api_simulate()` |
| Consulter métriques / rapport | `src/models/report.py`, dashboard Next.js |
| Surveiller le drift | `src/drift/monitor.py · run_drift_check()` |
| Relancer un cycle (CD) | `app/__init__.py · api_retrain()`, `cd-monitor.yml` |
| Entraîner et évaluer | `scripts/run_pipeline.py` |
| Empaqueter Docker | `.github/workflows/ci-cd.yml · docker-package` |
