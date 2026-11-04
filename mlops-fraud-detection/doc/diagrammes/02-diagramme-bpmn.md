# 02 — Diagramme BPMN (processus métier)

> **Catégorie : analyse des besoins** — représente les **processus métier**
> et les étapes d'une activité, avec les décisions et les responsabilités.

## Objectif

Décrire le processus de bout en bout en **deux pistes** :

1. **Traitement d'une transaction** (temps réel, de l'émission du paiement à
   la décision) ;
2. **Maintenance MLOps** (périodique : monitoring du drift → ré-entraînement
   → redéploiement conditionné à la baseline).

## Diagramme

![Diagramme BPMN](images/02-bpmn.png)

```mermaid
flowchart LR
    %% ============ PISTE 1 : TRAITEMENT D'UNE TRANSACTION ============
    subgraph lane_client["Client bancaire"]
        direction TB
        b1(["Transaction émise<br>(paiement marchand)"])
    end

    subgraph lane_sys["Système de détection — Flask + modèle"]
        direction TB
        s1["Réception et validation<br>des 12 champs"]
        g1{"Entrées valides ?"}
        s2["Scoring du modèle<br>(probabilité de fraude)"]
        g2{"Probabilité ≥<br>seuil appris ?"}
        s3(["Transaction autorisée"])
        s4(["Alerte fraude"])
        db1[("Journal Data Live (SQLite)")]
    end

    subgraph lane_analyste["Analyste fraude"]
        direction TB
        a1["Revue manuelle de l'alerte"]
        g3{"Fraude confirmée ?"}
        a2(["Transaction bloquée<br>· carte opposée"])
        a3(["Label réel enregistré<br>(0 ou 1)"])
    end

    subgraph lane_mlops["Maintenance MLOps — périodique"]
        direction TB
        m1["Analyse du drift<br>(PSI / KS / TV + taux prédit)"]
        g4{"Dérive significative ou<br>performance dégradée ?"}
        m2["Ré-entraînement<br>(nouvelle itération)"]
        g5{"Baseline atteinte ?<br>recall ≥ 0.85 · F1 ≥ 0.80"}
        m3(["Nouvelle version déployée<br>+ rechargement à chaud"])
        m4(["Ancien modèle conservé"])
    end

    %% ============ FLUX PISTE 1 ============
    b1 --> s1 --> g1
    g1 -- "non" --> err(["Requête rejetée<br>(HTTP 400)"])
    g1 -- "oui" --> s2 --> g2
    g2 -- "non" --> s3
    g2 -- "oui" --> s4 --> a1 --> g3
    g3 -- "oui" --> a2 --> a3
    g3 -- "non" --> a3
    s3 --> db1
    a3 --> db1

    %% ============ FLUX PISTE 2 ============
    db1 -.-> m1 --> g4
    g4 -- "non" --> m4
    g4 -- "oui" --> m2 --> g5
    g5 -- "non" --> m4
    g5 -- "oui" --> m3

    classDef laneStart fill:#F0FDFA,stroke:#0F766E,stroke-width:2px,color:#1E293B
    classDef action fill:#F8FAFC,stroke:#64748B,stroke-width:1.5px,color:#1E293B
    classDef decision fill:#FFF7ED,stroke:#D97706,stroke-width:2px,color:#1E293B
    classDef okNode fill:#F0FDF4,stroke:#059669,stroke-width:2px,color:#064E3B
    classDef fraudNode fill:#FEF2F2,stroke:#DC2626,stroke-width:2px,color:#7F1D1D
    classDef errorNode fill:#FEF2F2,stroke:#DC2626,stroke-width:1.5px,color:#7F1D1D
    classDef dataNode fill:#EFF6FF,stroke:#3B82F6,stroke-width:1.5px,color:#1E293B

    class b1 laneStart
    class s1,s2,a1,m1,m2 action
    class g1,g2,g3,g4,g5 decision
    class s3,a2,a3,m3,m4 okNode
    class s4 fraudNode
    class err errorNode
    class db1 dataNode
```

## Lecture

- Les **rectangles** sont des tâches, les **losanges** des passerelles
  (décisions), les **cylindres** la persistance, les **stadiums** les
  événements de fin ;
- **Piste 1** : une entrée invalide est rejetée (HTTP 400) ; sinon le modèle
  score la transaction. Sous le seuil → autorisée ; au-dessus → alerte
  soumise à la revue de l'analyste. **Dans tous les cas** la prédiction (et
  le label réel dès confirmation) est journalisée en SQLite ;
- **Piste 2** : le journal Data Live alimente le monitoring. Une dérive
  (ou une dégradation) déclenche un ré-entraînement qui **ne redéploie que
  si la baseline est repassée** — sinon l'ancien modèle est conservé.

## Correspondance code

| Élément BPMN | Implémentation |
|---|---|
| Réception + validation | `app/__init__.py · api_predict()` → `app/validation.py` |
| Scoring + décision seuil | `app/__init__.py · ModelService.predict()` |
| Journal Data Live | `app/db.py · save_prediction()` |
| Revue analyste / label réel | `app/db.py · get_labeled_predictions()` |
| Analyse du drift | `src/drift/monitor.py · run_drift_check()` |
| Ré-entraînement + gate | `scripts/run_pipeline.py`, `src/models/validate.py` |
| Déploiement conditionnel | `.github/workflows/ci-cd.yml · needs: train-evaluate` |
