# 07 — Diagrammes d'états-transitions

> **Catégorie : conception UML** — montrent les différents **états d'un
> objet** et les événements qui provoquent leur changement.

## Objectif

Suivre deux objets centraux :

- **A. le modèle** : de son absence initiale jusqu'au service en production,
  y compris les cycles de ré-entraînement (boucle CD) ;
- **B. une requête de prédiction** : du POST à son exploitation analytique.

## A — Cycle de vie du modèle

![États du modèle](images/07a-etats-modele.png)

```mermaid
stateDiagram-v2
    direction TB

    [*] --> NonEntraîne : installation du dépôt
    NonEntraîne --> EnEntraînement : run_pipeline.py lancé
    EnEntraînement --> Entraîné : RF + XGBoost entraînés<br>seuil optimal trouvé

    state Entraîné <<choice>>
    Entraîné --> Validé : baseline atteinte<br>recall ≥ 0.85, F1 ≥ 0.80,<br>précision ≥ 0.55
    Entraîné --> ÉchecBaseline : gate de validation refusé
    ÉchecBaseline --> EnEntraînement : nouvelle itération (--seed)

    Validé --> Déployé : image Docker construite<br>ou modèle chargé par l'API
    Déployé --> EnService : requêtes de production
    EnService --> EnService : prédictions journalisées<br>(Data Live)
    EnService --> DériveDétectée : monitoring CD<br>(drift ou dégradation)
    DériveDétectée --> EnEntraînement : relance automatique<br>d'un nouveau cycle
    Validé --> [*] : version archivée<br>(registry.json)

    note right of DériveDétectée
        Alerte CML publiée +
        workflow ci-cd.yml relancé
        avec le motif « drift »
    end note
```

**Lecture** — points clés :
- le pseudo-état **choice** après « Entraîné » matérialise le **gate de
  baseline** : un échec renvoie au ré-entraînement, jamais au déploiement ;
- l'**auto-transition** de `EnService` représente le service continu
  (chaque prédiction journalisée) ;
- la boucle `EnService → DériveDétectée → EnEntraînement` est le cœur de la
  boucle CD : elle garantit qu'**aucune version obsolète n'est maintenue en
  service** si le trafic s'écarte des données d'apprentissage.

## B — Cycle de vie d'une requête de prédiction

![États d'une requête](images/07b-etats-requete.png)

```mermaid
stateDiagram-v2
    direction LR

    [*] --> Reçue : POST /predict ou /api/predict
    Reçue --> Rejetée : validation KO<br>(HTTP 400)
    Rejetée --> [*]
    Reçue --> Analysée : validation OK
    Analysée --> Enregistrée : verdict + probabilité<br>écrits en SQLite
    Enregistrée --> Étiquetée : label réel confirmé<br>(simulation ou enquête)
    Étiquetée --> [*] : exploitée par le<br>suivi de performance
```

**Lecture** — une requête soit meurt à la validation (`Rejetée`), soit suit
le chemin complet jusqu'à l'**étiquetage** : c'est l'état `Étiquetée`
(label réel disponible) qui permet de mesurer la performance réelle du
modèle (recall/precision/F1 live).

## Correspondance code

| État / transition | Implémentation |
|---|---|
| `EnEntraînement` | `scripts/run_pipeline.py` |
| `Entraîné → Validé/ÉchecBaseline` | `src/models/validate.py · check_baseline()` |
| `Validé → Déployé` | `Dockerfile` + `.github/workflows/ci-cd.yml` |
| `Déployé → EnService` | `ModelService.load()` au démarrage |
| `EnService → DériveDétectée` | `scripts/check_drift.py` (code 2), `cd-monitor.yml` |
| Requête : `Reçue → Rejetée` | `app/validation.py` (HTTP 400) |
| Requête : `Analysée → Enregistrée` | `app/db.py · save_prediction()` |
| Requête : `Enregistrée → Étiquetée` | `true_label` (simulation `/api/simulate/live` ou enquête) |
