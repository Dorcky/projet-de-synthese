# Cahier des charges 

## Détection de fraude par carte bancaire

**Projet :** créer un système automatique qui aide les analystes antifraude à détecter les transactions frauduleuses et à prioriser les alertes.

---

## 1. Contexte et problème

Une plateforme de paiement reçoit chaque jour un grand nombre de transactions. Une petite partie est frauduleuse, mais il est impossible de les vérifier toutes manuellement.

Les règles fixes utilisées aujourd’hui peuvent laisser passer des fraudes ou signaler à tort des clients légitimes. De plus, les comportements de fraude changent avec le temps.

**Problème :**

> Comment détecter automatiquement les fraudes, limiter les fausses alertes et maintenir la performance du modèle malgré l’évolution des comportements ?

---

## 2. Parties prenantes

| Acteur | Rôle | Besoin |
| --- | --- | --- |
| Analyste antifraude | Utilisateur principal | Voir les transactions les plus suspectes en priorité |
| Équipe data / MLOps | Construit et maintient le système | Pipeline automatisé et reproductible |
| Management | Suit les résultats | Indicateurs clairs de performance |
| Clients | Sont concernés par les décisions | Protection sans blocage injustifié |
| CI/CD | Automatise tests et déploiements | Mise en production fiable |

---

## 3. Objectifs et critères d’acceptation

Le système doit détecter un maximum de fraudes tout en limitant les fausses alertes.

| Objectif | Indicateur | Cible |
| --- | --- | --- |
| Détecter les fraudes | Rappel | ≥ 0,85 |
| Limiter les fausses alertes | Précision | ≥ 0,55 |
| Équilibrer les résultats | F1-score | ≥ 0,80 |
| Mesurer la qualité du modèle | ROC-AUC | ≥ 0,90 |
| Détecter les changements | Surveillance de dérive | Quotidienne |
| Réagir à une dérive | Réentraînement | En moins de 24 h |

Le projet sera validé si le modèle produit une probabilité de fraude, si les seuils sont atteints, si l’API fonctionne, si les tests passent et si la dérive déclenche un réentraînement.

---

## 4. Exigences

### Fonctionnelles

Le système doit :

- Recevoir les données d’une transaction.
- Calculer une probabilité de fraude.
- Retourner une décision : légitime, à examiner ou alerte élevée.
- Journaliser chaque prédiction.
- Surveiller les données et détecter une dérive.
- Déclencher un réentraînement automatique.
- Afficher les résultats dans un tableau de bord.

### Non fonctionnelles

Le système doit être :

- Rapide.
- Fiable.
- Reproductible.
- Sécurisé.
- Automatisé.
- Documenté.

---

## 5. Données, risques et périmètre

Le projet utilisera des données synthétiques de transactions, étiquetées comme frauduleuses ou légitimes. Les variables comprendront le montant, l’heure, la distance du domicile, la fréquence des transactions et la catégorie de marchand.

Les données seront séparées en entraînement, validation et test. Le jeu de test servira uniquement à mesurer la performance finale.

**Principaux risques :**

- Dérive des comportements.
- Données synthétiques peu réalistes.
- Très peu de fraudes dans les données.
- Bruit dans les étiquettes.

**Dans le périmètre :** préparation des données, entraînement, API, journalisation, tableau de bord, surveillance de dérive et réentraînement.

**Hors périmètre :** blocage automatique des transactions, données personnelles réelles, SHAP et streaming temps réel.

---

## 6. Hypothèses et validation

Le projet suppose que les données synthétiques sont suffisamment réalistes, que le taux de fraude reste faible et que les analystes confirmeront les alertes.

La validation se fera en mesurant les performances sur le jeu de test, en testant l’API, en exécutant les tests automatisés, en déployant l’application avec Docker et en simulant une dérive pour vérifier le réentraînement.

**Objectif final :** aider les analystes à se concentrer sur les transactions les plus risquées, tout en maintenant la performance du modèle dans le temps.