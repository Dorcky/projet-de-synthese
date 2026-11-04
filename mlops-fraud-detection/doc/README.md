# 📚 Documentation du projet — Prédicteur de Fraude sur Cartes Bancaires

Bienvenue dans le répertoire `doc/`. Cette documentation a été conçue pour qu'un
**programmeur, un data scientist ou un exploitant se situe en moins de cinq
minutes** : chaque document explique un aspect du projet, indique les fichiers
concernés et donne les commandes pour l'essayer immédiatement.

---

## Carte des documents

| # | Document | Contenu | Pour qui ? |
|---|----------|---------|------------|
| 01 | [`01-presentation-projet.md`](01-presentation-projet.md) | Le projet, son objectif, son architecture et son cycle de vie MLOps (CI → déploiement → monitoring → drift → ré-entraînement) | Tout le monde — **commencez ici** |
| 02 | [`02-interface-utilisateur.md`](02-interface-utilisateur.md) | Les deux interfaces (Flask et tableau de bord), mode d'emploi pas à pas, exemples `curl` | Utilisateurs / testeurs |
| 03 | [`03-fonctionnalites.md`](03-fonctionnalites.md) | Le catalogue détaillé des fonctionnalités : ce que fait l'application, comment s'en servir, où c'est implémenté | Utilisateurs / développeurs |
| 04 | [`04-methodologie-entrainement.md`](04-methodologie-entrainement.md) | Méthodologie ML complète : données déséquilibrées, split, pondération des classes, seuil optimal, baseline, évaluation, ré-entraînement | Data scientists |
| 05 | [`05-dictionnaire-code.md`](05-dictionnaire-code.md) | **Dictionnaire fonctionnalités → fichiers** : « où est implémentée telle fonctionnalité ? », fonctions clés, artefacts, routes API | Développeurs / reprise de code |

Le [`README.md`](../README.md) à la racine du dépôt reste le point d'entrée :
il contient le **guide de démarrage pas à pas** (installation, pipeline,
lancement, Docker, dépannage) pour faire tourner l'application sans souci.

### 🗺️ Répertoire [`diagrammes/`](diagrammes/README.md)

14 diagrammes complets (images PNG haute résolution + **sources Mermaid
éditables** rendues nativement par GitHub) : cas d'utilisation, BPMN, user
journey map, classes, séquence, activités, états-transitions, composants,
déploiement, MCD/ERD, MLD relationnel, wireframe, user flow et sitemap —
tous adaptés au projet réel. → [`diagrammes/README.md`](diagrammes/README.md)

---

## Par où commencer selon votre profil

```
                   ┌─────────────────────────────┐
                   │  « Je veux juste lancer     │
                   │    l'application »          │
                   └──────────────┬──────────────┘
                                  ▼
              README.md § Démarrer l'application pas à pas
                                  │
        ┌─────────────────────────┼──────────────────────────┐
        ▼                         ▼                          ▼
  « Je découvre             « Je veux utiliser          « Je vais modifier
  le projet »               l'interface »               le code »
        │                         │                          │
        ▼                         ▼                          ▼
  01-presentation-projet    02-interface-utilisateur    05-dictionnaire-code
        │                         │                          │
        ▼                         ▼                          ▼
  04-methodologie-          03-fonctionnalites          04-methodologie-
  entrainement                                          entrainement
```

---

## Conventions utilisées dans cette documentation

- Les **chemins** sont relatifs à la racine du dépôt `mlops-fraud-detection/`
  (ex. `src/models/train.py`).
- Les **fonctions** sont citées sous la forme `fichier.py · fonction()`.
- Les **commandes** à taper sont précédées de `$` et s'exécutent depuis la
  racine du dépôt (environnement virtuel activé).
- La configuration centrale est `config/config.yaml` : la plupart des seuils
  (baseline, drift, split, hyperparamètres) s'y ajustent sans toucher au code.

---

## Vue ultra-courte (30 secondes)

```bash
$ pip install -r requirements.txt      # dépendances
$ python scripts/run_pipeline.py       # données → entraînement → rapport CML
$ python app/flask_app.py              # interface sur http://localhost:5000
$ pytest tests/ -q                     # 24 tests unitaires
```

Une transaction frauduleuse typique : montant élevé, paiement `online`,
heure nocturne, grande distance du domicile, rafales de transactions →
le modèle renvoie **« Transaction FRAUDULEUSE »** avec son score de
probabilité. Chaque prédiction est enregistrée en SQLite (« Data Live »)
puis surveillée par le module de **Data Drift**, qui peut déclencher un
nouveau cycle d'entraînement (boucle CD).
