# 06 — Diagramme d'activités

> **Catégorie : conception UML** — décrit les étapes et les décisions d'un
> processus (équivalent UML de l'organigramme de traitement).

## Objectif

Détailler le **traitement interne d'une requête de prédiction**, de la
réception des champs à la réponse à l'utilisateur, en montrant les deux
points de décision : validation des entrées et comparaison au seuil.

## Diagramme

![Diagramme d'activités](images/06-activites.png)

```mermaid
flowchart TB
    start(["Début — une transaction est à analyser"])
    receive[/"Réception des 12 champs<br>formulaire HTML ou JSON"/]
    validate{"Validation des entrées<br>bornes, types, catégories"}
    errors[/"Erreurs affichées en clair UI<br>ou HTTP 400 sur l'API"/]
    stop_reject(["Fin — requête rejetée"])
    features["Préparation du vecteur<br>ordre FEATURE_ORDER"]
    preprocess["Prétraitement<br>StandardScaler + OneHotEncoder"]
    predict["Prédiction de la<br>probabilité de fraude p"]
    threshold{"p ≥ seuil appris ?<br>ex. 0.20"}
    fraud["Verdict FRAUDULEUSE<br>badge rouge"]
    legit["Verdict LÉGITIME<br>badge vert"]
    display[/"Affichage verdict + probabilité %<br>+ seuil appliqué"/]
    save["Journalisation SQLite<br>payload, verdict, score, version"]
    monitor["La ligne alimente ensuite<br>drift check · performance live"]
    finish(["Fin — réponse renvoyée à l'utilisateur"])

    start --> receive --> validate
    validate -- "non" --> errors --> stop_reject
    validate -- "oui" --> features --> preprocess --> predict --> threshold
    threshold -- "oui" --> fraud --> display
    threshold -- "non" --> legit --> display
    display --> save --> monitor --> finish

    classDef startEnd fill:#F0FDFA,stroke:#0F766E,stroke-width:2px,color:#1E293B
    classDef action fill:#F8FAFC,stroke:#64748B,stroke-width:1.5px,color:#1E293B
    classDef decision fill:#FFF7ED,stroke:#D97706,stroke-width:2px,color:#1E293B
    classDef error fill:#FEF2F2,stroke:#DC2626,stroke-width:1.5px,color:#7F1D1D
    classDef fraudNode fill:#FEF2F2,stroke:#DC2626,stroke-width:2px,color:#7F1D1D
    classDef okNode fill:#F0FDF4,stroke:#059669,stroke-width:2px,color:#064E3B
    classDef io fill:#EFF6FF,stroke:#3B82F6,stroke-width:1.5px,color:#1E293B

    class start,finish,stop_reject startEnd
    class receive,display io
    class features,preprocess,predict,save,monitor action
    class validate,threshold decision
    class errors error
    class fraud fraudNode
    class legit okNode
```

## Lecture

- **Parallélogrammes** = entrées/sorties ; **losanges** = décisions ;
- la **première décision** (validation) court-circuite tout le processus en
  cas d'erreur — aucune donnée invalide n'atteint le modèle ;
- la **seconde décision** applique le seuil appris automatiquement (ex.
  0.20 pour l'itération v1.3 — cf. doc 04, § 6) ;
- la journalisation a lieu **quel que soit le verdict** : les deux branches
  confluent vers `save` — condition indispensable au monitoring.

## Correspondance code

| Activité | Implémentation |
|---|---|
| Réception des champs | `POST /predict` (form) ou `POST /api/predict` (JSON) |
| Validation | `app/validation.py · validate_transaction()` |
| Préparation du vecteur | `FEATURE_ORDER` (`src/utils/helpers.py`) |
| Prétraitement | `models/preprocessor.joblib` (`transform`) |
| Prédiction | `ModelService.predict()` → `predict_proba` |
| Décision de seuil | `proba >= artifact["threshold"]` |
| Journalisation | `app/db.py · save_prediction()` |
