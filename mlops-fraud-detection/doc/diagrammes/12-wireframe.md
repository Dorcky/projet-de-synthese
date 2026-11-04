# 12 — Wireframe (maquette basse fidélité)

> **Catégorie : conception UI/UX** — représente la **structure des écrans**
> sans couleurs ni détails graphiques.

## Objectif

Fixer la **structure de l'écran principal** de l'interface Flask (page de
saisie d'une transaction) avant tout développement : trois zones
fonctionnelles et une hiérarchie claire.

## Wireframe

![Wireframe de l'interface Flask](images/12-wireframe.png)

## Description des zones

| Zone | Contenu | Composants | Implémentation |
|---|---|---|---|
| **1. En-tête** | Titre de l'application + version du modèle chargé + rappel « Data Live » | bandeau sombre, badge de version | `templates/index.html → header` |
| **2. Résultat** *(visible après soumission)* | Badge verdict (vert « LÉGITIME » / rouge « FRAUDULEUSE »), jauge de probabilité, ligne seuil + version | encadré conditionnel Jinja `{% if result %}` | `index.html → result` |
| **3. Formulaire** | 12 champs obligatoires : 10 numériques (bornes métier affichées) + 2 listes fermées (8 catégories marchand, 4 types) | grille responsive 3 colonnes, champs pré-remplis d'exemples | `index.html → form POST /predict` |
| **4. Pied de page** | Rappel du projet | bandeau discret | `index.html → footer` |

## Règles d'interaction représentées

- **Champ obligatoire** marqué d'un astérisque rouge (`*`) — toute absence
  bloque la soumission ;
- les **bornes** sont rappelées dans le libellé (ex. `Montant (€)
  [0.5–30000]`) pour réduire les erreurs de saisie — miroir des règles
  `NUMERIC_RULES` de `app/validation.py` ;
- les **erreurs** de validation s'affichent dans un encadré orange listant
  chaque problème champ par champ (représenté par la zone 2 en cas
  d'échec) ;
- le **bouton d'action principal** est unique et visible : « ANALYSER LA
  TRANSACTION » (≥ 44 px de haut, cible tactile).

## Conventions graphiques du wireframe

- **Traits pleins** = éléments fixes de la page ;
- **Traits pointillés** = zone conditionnelle (résultat) ;
- **Barres grises** = textes/images placeholders ;
- **Fond hachuré** dans la jauge = proportion de probabilité de fraude.

> La maquette haute-fidélité réelle est `app/templates/index.html`
> (palette teal/slate, responsive). Ce wireframe sert de référence de
> structure, pas de style.
