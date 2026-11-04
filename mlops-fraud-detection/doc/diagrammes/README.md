# 🗺️ Répertoire `diagrammes/` — 14 diagrammes du projet

Ce répertoire contient **tous les diagrammes** du Prédicteur de fraude sur
cartes bancaires, organisés selon le cycle de conception logiciel. Chaque
diagramme est **adapté au projet réel** : acteurs, classes, tables et écrans
renvoient aux fichiers réellement présents dans le dépôt.

## Formats fournis

| Format | Emplacement | Usage |
|---|---|---|
| **Image PNG** (rendu haute résolution ×2) | `images/*.png` | consultation immédiate, présentations |
| **Source Mermaid** | blocs ` ```mermaid ` dans chaque `.md` + `mmd/*.mmd` | **modifiable et versionnable** ; rendu natif par GitHub/GitLab |
| **Wireframe HTML** | `html/12-wireframe.html` | source de la maquette basse fidélité |

> Astuce : pour modifier un diagramme, éditez le `.mmd` (ou le bloc
> Mermaid), puis relancez :
> `mmdc -i mmd/<fichier>.mmd -o images/<fichier>.png -c mermaid-config.json -b white -s 2`

---

## 1️⃣ Diagrammes d'analyse des besoins

*Comprendre ce que l'application doit faire et ce que les utilisateurs attendent.*

| # | Diagramme | Fichier | Image |
|---|---|---|---|
| 01 | **Cas d'utilisation** — 5 acteurs (opérateur, analyste, développeur, CI, cron) × 11 cas d'usage, relations « include » | [`01-diagramme-cas-utilisation.md`](01-diagramme-cas-utilisation.md) | `images/01-use-case.png` |
| 02 | **BPMN** — 2 pistes métier : traitement d'une transaction (temps réel) + maintenance MLOps (périodique), 4 couloirs | [`02-diagramme-bpmn.md`](02-diagramme-bpmn.md) | `images/02-bpmn.png` |
| 03 | **User Journey Map** — parcours de l'opérateur en 5 phases avec scores de satisfaction + tableau émotions/points de contact | [`03-user-journey-map.md`](03-user-journey-map.md) | `images/03-user-journey.png` |

## 2️⃣ Diagrammes UML de conception

*Concevoir et documenter l'architecture pour les développeurs.*

| # | Diagramme | Fichier | Image |
|---|---|---|---|
| 04 | **Classes** — 13 classes réelles du dépôt (Flask, ModelService, drift, pipeline ML) et leurs relations | [`04-diagramme-classes.md`](04-diagramme-classes.md) | `images/04-classes.png` |
| 05 | **Séquence** — 2 scénarios chronologiques : prédiction d'une transaction ; dérive → ré-entraînement → rechargement à chaud | [`05-diagramme-sequence.md`](05-diagramme-sequence.md) | `images/05a…05b.png` |
| 06 | **Activités** — traitement interne d'une requête : validation, prétraitement, seuil, journalisation | [`06-diagramme-activites.md`](06-diagramme-activites.md) | `images/06-activites.png` |
| 07 | **États-transitions** — cycle de vie du modèle (NonEntraîné → EnService → Dérive → ré-entraînement) + cycle d'une requête | [`07-diagramme-etats-transitions.md`](07-diagramme-etats-transitions.md) | `images/07a…07b.png` |
| 08 | **Composants** — navigateur, dashboard Next.js, service Flask, couche données, CI/CD et leurs dépendances | [`08-diagramme-composants.md`](08-diagramme-composants.md) | `images/08-composants.png` |
| 09 | **Déploiement** — nœuds physiques : conteneur Docker, volume `/data`, GHCR, runners GitHub Actions | [`09-diagramme-deploiement.md`](09-diagramme-deploiement.md) | `images/09-deploiement.png` |

## 3️⃣ Diagrammes de conception de base de données

*Structurer les données de l'application.*

| # | Diagramme | Fichier | Image |
|---|---|---|---|
| 10 | **Entité-Association (MCD/ERD)** — 6 entités du domaine (CLIENT, TRANSACTION, ANALYSE, MODEL_VERSION, LOT, CONTROLE_DRIFT) + cardinalités | [`10-diagramme-entite-association.md`](10-diagramme-entite-association.md) | `images/10-mcd-erd.png` |
| 11 | **Relationnel (MLD)** — schéma réel SQLite : tables `predictions` et `drift_checks`, PK/FK, index, cycle de vie des lignes | [`11-diagramme-relationnel.md`](11-diagramme-relationnel.md) | `images/11-mld-relationnel.png` |

## 4️⃣ Diagrammes de conception UI/UX

*Préparer visuellement l'application avant le développement.*

| # | Diagramme | Fichier | Image |
|---|---|---|---|
| 12 | **Wireframe** — maquette basse fidélité de l'écran de saisie (4 zones, 12 champs, règles d'interaction) | [`12-wireframe.md`](12-wireframe.md) | `images/12-wireframe.png` |
| 13 | **User Flow** — chemins cliquables : saisie → boucle de correction → verdict (fraude/légitime) → action → Data Live | [`13-user-flow.md`](13-user-flow.md) | `images/13-user-flow.png` |
| 14 | **Sitemap** — arborescence complète : écrans Flask, 5 onglets du dashboard, 10 endpoints API, documentation | [`14-sitemap.md`](14-sitemap.md) | `images/14-sitemap.png` |

---

## correspondance avec la numérotation de référence

Les numéros 01-14 suivent l'ordre logique de conception ; la correspondance
avec la nomenclature classique (5-18) est : 01↔5 (use case), 02↔6 (BPMN),
03↔7 (journey map), 04↔8 (classes), 05↔9 (séquence), 06↔10 (activités),
07↔11 (états), 08↔12 (composants), 09↔13 (déploiement), 10↔14 (MCD/ERD),
11↔15 (MLD), 12↔16 (wireframe), 13↔17 (user flow), 14↔18 (sitemap).

## Palette & conventions

- **Teal** `#0F766E` : écrans, composants applicatifs, début/fin ;
- **Slate** `#64748B` : tâches et actions internes ;
- **Ambre** `#D97706` : décisions / passerelles ;
- **Rouge** `#DC2626` : fraude / erreurs ; **Vert** `#059669` : légitime / succès ;
- **Bleu** `#3B82F6` : données & persistance ; **Violet** `#7C3AED` : GitHub.

Chaque document `.md` contient en fin de page une table de
**correspondance diagramme → code** (fichiers et fonctions réelles).
Le dictionnaire complet fichier par fichier se trouve dans
[`../05-dictionnaire-code.md`](../05-dictionnaire-code.md).
