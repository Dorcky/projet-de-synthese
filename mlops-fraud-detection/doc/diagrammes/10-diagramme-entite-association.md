# 10 — Diagramme Entité-Association (MCD / ERD)

> **Catégorie : conception de base de données** — représente les **entités**,
> leurs **attributs** et les **relations** entre elles (modèle conceptuel).

## Objectif

Modéliser le **domaine métier** de la détection de fraude indépendamment de
l'implémentation : un client émet des transactions ; chaque transaction fait
l'objet d'une analyse produite par une version de modèle ; les lots de
transactions sont périodiquement contrôlés pour la dérive.

## Diagramme

![MCD / ERD](images/10-mcd-erd.png)

```mermaid
erDiagram
    CLIENT ||--o{ TRANSACTION : émet
    TRANSACTION ||--|| ANALYSE : "fait l'objet de"
    MODEL_VERSION ||--o{ ANALYSE : "produit"
    LOT_DE_TRANSACTIONS ||--o{ CONTROLE_DRIFT : "est contrôlé par"

    CLIENT {
        string identifiant_client
        string profil
        number montant_median_habituel
        number montant_moyen_30j
        int anciennete_compte_jours
    }
    TRANSACTION {
        string id_transaction
        number montant
        int heure_locale
        number distance_domicile_km
        number ratio_montant_median
        int nb_transactions_24h
        int nb_transactions_7j
        number score_risque_localisation
        string categorie_marchand
        string type_transaction
        datetime horodatage
    }
    ANALYSE {
        string id_analyse
        number probabilite_fraude
        float seuil_applique
        int verdict_0_ou_1
        string label_reel_nullable
    }
    MODEL_VERSION {
        string version
        date date_entrainement
        string algorithme
        dict hyperparametres
        float seuil_decision
        dict metriques_test
        bool baseline_validee
    }
    LOT_DE_TRANSACTIONS {
        string id_lot
        int nb_echantillons
        string source
    }
    CONTROLE_DRIFT {
        string id_controle
        datetime date_controle
        int nb_variables_en_derive
        bool derive_detectee
        bool reentrainement_declenche
        dict details_par_variable
    }
```

## Lecture (cardinalités)

| Relation | Cardinalité | Sens |
|---|---|---|
| CLIENT — TRANSACTION | 1 — 0..N | un client émet zéro ou plusieurs transactions |
| TRANSACTION — ANALYSE | 1 — 1 | chaque transaction est analysée exactement une fois |
| MODEL_VERSION — ANALYSE | 1 — 0..N | une version de modèle produit de nombreuses analyses |
| LOT_DE_TRANSACTIONS — CONTROLE_DRIFT | 1 — 0..N | un lot peut faire l'objet de plusieurs contrôles de drift |

## Notes de conception

- `ANALYSE.label_reel` est **nullable** : le label n'est connu qu'après la
  revue de l'analyste (ou la simulation avec labels connus) — c'est
  l'état « Étiquetée » du diagramme 07-B ;
- `MODEL_VERSION` est maintenue hors base, dans les artefacts
  (`models/metadata.json` + `models/registry.json`) : le MCD la considère
  comme entité de référence ;
- les attributs de `TRANSACTION` correspondent exactement aux 12 variables
  d'entrée du modèle (`src/utils/helpers.py · FEATURE_ORDER`) ;
- la dérive est analysée **par lot** (fenêtre de requêtes live ≥
  `drift.min_live_samples`), d'où l'entité `LOT_DE_TRANSACTIONS`.

## Correspondance code

| Entité MCD | Réalisation |
|---|---|
| TRANSACTION + ANALYSE | table `predictions` (payload_json + verdict + probabilité) |
| MODEL_VERSION | `models/metadata.json`, `models/registry.json` |
| CONTROLE_DRIFT + LOT | table `drift_checks` (`n_samples`, `details_json`) |
| CLIENT | agrégé dans le payload (variables comportementales client) |
