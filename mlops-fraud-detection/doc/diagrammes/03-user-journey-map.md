# 03 — User Journey Map (parcours utilisateur)

> **Catégorie : analyse des besoins** — représente le **parcours de
> l'utilisateur** dans l'application, de son arrivée jusqu'à la réalisation
> de son objectif, avec la satisfaction à chaque étape.

## Objectif

Suivre l'**opérateur anti-fraude** (puis l'analyste pour la partie suivi)
à travers son utilisation type de l'application, et repérer les points de
friction (corrections de saisie, attente, traitement d'alerte).

## Diagramme

![User Journey Map](images/03-user-journey.png)

```mermaid
journey
    title Parcours de l'opérateur anti-fraude dans l'application
    section Arrivée
      Ouvrir l'interface Flask (port 5000): 4: Opérateur
      Vérifier la version du modèle affichée: 4: Opérateur
    section Saisie
      Renseigner les 12 champs de la transaction: 3: Opérateur
      Soumettre l'analyse: 4: Opérateur
      Corriger les erreurs de validation: 2: Opérateur
    section Analyse
      Attendre le verdict du modèle: 3: Opérateur
      Lire le verdict et le score de probabilité: 5: Opérateur
    section Décision
      Traiter une alerte « Frauduleuse »: 2: Opérateur
      Autoriser une transaction « Légitime »: 5: Opérateur
    section Suivi (analyste)
      Consulter les statistiques Data Live: 4: Analyste
      Analyser le drift et relancer si besoin: 3: Analyste
```

## Lecture détaillée (phases × actions × émotions)

| Phase | Étape | Action utilisateur | Pensée type | Émotion | Point de contact |
|---|---|---|---|---|---|
| **Arrivée** | 1 | Ouvrir `http://localhost:5000` | « Où dois-je saisir la transaction ? » | 🙂 | `GET /` (`templates/index.html`) |
| | 2 | Vérifier la version du modèle dans l'en-tête | « Le modèle chargé est-il à jour ? » | 🙂 | `health` / `model_version` affiché |
| **Saisie** | 3 | Renseigner les 12 champs (valeurs pré-remplies) | « Le montant est-il dans la borne ? » | 😐 | formulaire (10 numériques + 2 listes) |
| | 4 | Cliquer « Analyser la transaction » | — | 🙂 | `POST /predict` |
| | 5 | Corriger les erreurs si encadré orange | « Champ par champ, c'est clair » | 😖 | messages de `validation.py` |
| **Analyse** | 6 | Attendre le verdict (< 1 s) | — | 😐 | `ModelService.predict()` |
| | 7 | Lire le verdict + probabilité + jauge | « 97 % de fraude, c'est sans ambiguïté » | 😍 | badge rouge/vert + jauge |
| **Décision** | 8 | Traiter l'alerte fraude (revue, opposition) | « Je dois notifier l'équipe » | 😟 | processus métier |
| | 9 | Autoriser la transaction légitime | « Rien à faire de plus » | 😍 | — |
| **Suivi** | 10 | Consulter les stats Data Live | « Combien de requêtes aujourd'hui ? » | 🙂 | `GET /api/live/stats` |
| | 11 | Analyser le drift / relancer si besoin | « Le trafic dérive, il faut ré-entraîner » | 😐 | `POST /api/drift/check`, `POST /api/retrain` |

## Points clés pour l'équipe

- **Point de friction n°1** : la correction des erreurs de validation
  (score 2) — atténué par des messages en clair, champ par champ ;
- **Moment le plus satisfaisant** : la lecture du verdict avec son score
  (score 5) — la valeur perçue du produit ;
- **Zone d'effort** : le traitement d'une alerte fraude (score 2) sort du
  périmètre logiciel (revue humaine) mais produit le **label réel** qui
  alimente le suivi de performance — boucle vertueuse.
