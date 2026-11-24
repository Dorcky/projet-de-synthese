# Cahier des charges
## Détection de fraude par carte bancaire — Pipeline MLOps de bout en bout

> **Version :** 1.0 · **Date :** novembre 2026 · **Statut :** validé — critères d'acceptation atteints (itération v1.3 en production)
> **Document de décision** : ce cahier des charges fixe le périmètre, les engagements mesurables et les critères qui autorisent la mise en production.

---

## 0. Identification du besoin

| Élément | Contenu |
|---|---|
| **Contexte réel** | Une plateforme de paiement par carte bancaire traite en continu des dizaines de milliers de transactions. La fraude en ligne évolue sans cesse : montants, horaires, fréquences, localisations et catégories de marchands changent de semaine en semaine. |
| **Problème observable** | Sur 60 120 transactions historiques, 445 sont frauduleuses (0,74 %). Aucune équipe ne peut examiner manuellement ce volume. Les règles fixes laissent passer des fraudes, bloquent des clients légitimes, et tout modèle figé se dégrade silencieusement dans le temps. |
| **Utilisateur principal** | L'**analyste antifraude** (opérateur) : il consulte la décision du système, traite les alertes et confirme les cas. Utilisateurs secondaires : l'équipe data/MLOps (exploitation) et le management (suivi des KPI). |
| **Phrase-problème** | « Comment intercepter automatiquement **au moins 85 % des transactions frauduleuses** tout en limitant les fausses alertes, avec un système capable de **détecter seul sa propre dérive** et de **se réentraîner** ? » |

---

## 1. Pitch de 2 minutes (structure imposée)

- **Contexte et utilisateur** — Un analyste antifraude d'une plateforme de paiement trie des alertes dans un flux continu de transactions dont 0,74 % sont frauduleuses.
- **Problème et conséquence** — Sans détection automatique fiable, chaque fraude manquée est une perte directe ; chaque blocage injustifié frustre un client légitime et génère du coût support ; les règles statiques vieillissent et la dégradation est invisible.
- **Objectif mesurable (45 secondes)** — Sur un jeu de test intouchable (9 018 transactions) : rappel ≥ 0,85, précision ≥ 0,55, F1 ≥ 0,80. Résultat v1.3 : **rappel 93,9 %, précision 77,5 %, F1 84,9 %, ROC-AUC 0,970**, avec une porte de qualité bloquante avant tout déploiement.
- **Données disponibles ou à confirmer (30 secondes)** — 60 120 transactions étiquetées et 12 caractéristiques issues d'un simulateur réaliste ; en production, chaque prédiction et chaque contrôle de dérive sont journalisés dans SQLite ; vérité terrain disponible.
- **Principal risque et prochaine vérification (30 secondes)** — Le risque n° 1 est la dérive des comportements. Elle est couverte par une surveillance quotidienne (PSI, KS, variation totale) et un réentraînement automatique. Prochaine vérification : rejouer le contrôle de dérive et confirmer l'alerte dès que ≥ 2 variables dérivent.

---

## 2. Questions métier

| Question | Réponse |
|---|---|
| **Pourquoi ce problème compte-t-il ?** | Chaque fraude non détectée est une perte financière directe et un risque de confiance ; le volume rend la revue manuelle impossible ; l'automatisation du tri des alertes offre un retour sur investissement immédiat. |
| **Quelle activité actuelle serait améliorée ?** | Le tri manuel des alertes : les analystes examinent des transactions signalées par des règles fixes, très bruitées. Le scoring ML priorise les cas à forte probabilité de fraude grâce à un seuil calibré (0,20). |
| **Quel indicateur mesure le gain ?** | Le **rappel de la classe fraude** (part des fraudes interceptées) comme indicateur principal ; F1 et précision comme garde-fous ; en opérationnel : pertes évitées et taux de fausses alertes (0,2 % des transactions légitimes avec v1.3). |
| **Quelle erreur est la plus coûteuse ?** | Le **faux négatif** (fraude manquée) : perte immédiate et irréversible. Le faux positif coûte moins cher (simple vérification humaine). D'où la stratégie d'optimisation : **F1 maximal sous contrainte de rappel ≥ 0,85**. |

---

## 3. Questions données

| Question | Réponse |
|---|---|
| **Existe-t-il des données accessibles ?** | Oui : un générateur synthétique produit 60 120 transactions réalistes décrites par 12 caractéristiques (montant, heure, distance du domicile, fréquences 24 h / 7 j, catégorie de marchand, type de transaction…). En production, l'API journalise chaque prédiction dans SQLite. |
| **Qui autorise leur traitement ?** | Les données sont 100 % synthétiques : aucune donnée personnelle réelle n'est traitée. En cas de déploiement sur données réelles, une validation DPO / conformité RGPD et la minimisation des identifiants deviennent des prérequis (voir § 7 — contraintes). |
| **Y a-t-il une vérité terrain ?** | Oui : une étiquette binaire fraude / légitime, avec un bruit d'étiquettes contrôlé (~5 %) pour refléter les erreurs d'investigation réelles. En production, la confirmation des analystes alimente le suivi de performance. |
| **Peut-on construire une référence simple ?** | Oui : le modèle naïf « tout légitime » atteint 99,3 % d'exactitude avec 0 % de rappel — il prouve que l'accuracy seule est trompeuse. Les références bloquantes retenues : **rappel ≥ 0,85, F1 ≥ 0,80, précision ≥ 0,55**. |

---

# Le cahier des charges

## 4. § 1 — Contexte et description du problème

- Une plateforme de paiement par carte reçoit des transactions en continu ; **445 fraudes sur 60 120 transactions (0,74 %)**.
- Les schémas de fraude évoluent : la surveillance a déjà capté une dérive réelle (PSI 0,412 sur `nb_tx_24h`, plusieurs variables en alerte).
- Un modèle statique se dégrade en silence : sans surveillance ni réentraînement, la performance chute sans qu'aucun acteur ne s'en aperçoive.
- **Le besoin** : un système de détection automatique **reproductible**, mesuré contre des **baselines bloquantes**, et maintenu en performance **sans intervention manuelle**.

## 5. § 2 — Parties prenantes et utilisateurs

| Acteur | Rôle | Attente principale |
|---|---|---|
| Analyste antifraude | Utilisateur final : consulte la décision, traite et confirme les alertes | Décisions lisibles (probabilité + seuil), fausses alertes limitées |
| Équipe data / MLOps | Entraîne, déploie, surveille le modèle | Pipeline reproductible, artefacts versionnés, alertes de dérive fiables |
| Management / métier | Suit les indicateurs de performance | KPI objectifs (rappel, précision, F1), coûts maîtrisés |
| Clients porteurs | Subissent les décisions de blocage | Protection efficace sans friction excessive |
| CI GitHub Actions + planificateur | Acteurs automatisés : tests → pipeline → déploiement ; contrôle quotidien | Exécution fiable et traçable à chaque étape |

## 6. § 3 — Processus actuel et cible

| Processus **actuel** | Processus **cible** |
|---|---|
| Règles statiques de détection, vite obsolètes | Scoring automatique par API : probabilité + seuil optimisé (0,20) |
| Revue manuelle exhaustive impossible (60 120 transactions) | Priorisation automatique des alertes par probabilité de fraude |
| Aucun suivi de la dérive des comportements | Contrôle quotidien (PSI, KS, TV) avec alerte dès 2 variables en dérive |
| Déploiements manuels, non reproductibles | Chaîne CI/CD : tests → pipeline → porte qualité → image Docker → GHCR |
| Aucune mémoire des décisions | Journalisation SQLite (predictions, drift_checks) + dashboard 5 onglets |

## 7. § 4 — Objectifs métier et indicateurs

| # | Objectif | Indicateur | Cible | Résultat v1.3 | Statut |
|---|---|---|---|---|---|
| O1 | Interception des fraudes | Rappel classe fraude (test) | ≥ 0,85 | **0,939** | ✔ atteint |
| O2 | Maîtrise des fausses alertes | Précision classe fraude (test) | ≥ 0,55 | **0,775** | ✔ atteint |
| O3 | Équilibre rappel / précision | F1 classe fraude (test) | ≥ 0,80 | **0,849** | ✔ atteint |
| O4 | Séparation des classes | ROC-AUC (test) | ≥ 0,90 | **0,970** | ✔ atteint |
| O5 | Pérennité de la performance | Dérive détectée → réentraînement | < 24 h | Automatisé (cron quotidien) | ✔ atteint |
| O6 | Reproductibilité | Pipeline rejouable à l'identique | seed fixe | `--seed 42`, 24 tests verts | ✔ atteint |

## 8. § 5 — Périmètre et exclusions

**Dans le périmètre**
- Génération et préparation des données (split stratifié 70/15/15, préprocesseur standardisation + one-hot).
- Entraînement comparé RandomForest / XGBoost, pondération de classes, optimisation du seuil de décision.
- Porte de qualité bloquante + rapport CML automatique dans les pull requests.
- Empaquetage Docker (non-root, volume `/data`, HEALTHCHECK) publié sur GHCR.
- API Flask de 10 routes + journalisation SQLite (predictions, drift_checks).
- Dashboard Next.js de 5 onglets (Vue d'ensemble, Métriques, Pipeline, Prédiction, Drift).
- Surveillance de dérive (PSI, KS, TV) et réentraînement automatique déclenché sur alerte.

**Hors périmètre (exclusions)**
- Données personnelles réelles : le projet est mené exclusivement sur données synthétiques.
- Blocage automatique des paiements : la décision finale reste humaine.
- Explicabilité par transaction (SHAP) — perspective.
- Streaming temps réel (Kafka), registre multi-modèles, A/B testing — perspectives.
- Authentification avancée / IAM du dashboard ; conformité PCI-DSS complète.

## 9. § 6 — Exigences priorisées (MoSCoW)

| Priorité | Exigences |
|---|---|
| **MUST** | Prédire une probabilité de fraude par transaction (12 champs validés, réponse 400 explicite) · rappel test ≥ 0,85 · API `/predict` + `/health` · journalisation des prédictions · porte de qualité bloquante avant déploiement |
| **SHOULD** | Dashboard de suivi · contrôle de dérive quotidien automatisé · réentraînement déclenché sur alerte · image Docker versionnée sur GHCR · suite de 24 tests pytest |
| **COULD** | Simulation de trafic live (`/api/simulate/live`) · statistiques de performance continues · rapport CML enrichi (courbes ROC / PR, importances) |
| **WON'T** | Blocage automatique des transactions · explicabilité SHAP · traitement de données réelles (cette version) |

## 10. § 7 — Données et contraintes

**Données**
- 60 120 transactions, 445 fraudes (0,74 %) ; 12 caractéristiques (10 numériques + 2 catégorielles), 22 après encodage.
- Découpage stratifié 70 / 15 / 15 : 42 084 train / 9 018 validation / 9 018 test, seed 42.
- Étiquettes avec bruit contrôlé (~5 %) ; en production : tables `predictions` et `drift_checks`.

**Contraintes**
- **Techniques** : Python 3.11, scikit-learn + XGBoost, Flask + Gunicorn, SQLite, Docker (non-root, volume `/data`, HEALTHCHECK), GitHub Actions.
- **Qualité** : baselines bloquantes ; le seuil est optimisé uniquement sur la validation (le test reste intouchable).
- **Éthiques / légales** : aucune donnée réelle ; en déploiement réel → RGPD, minimisation des données, auditabilité des décisions.
- **Opérationnelles** : latence de scoring faible, continuité de service (rechargement du modèle à chaud), documentation à jour (`doc/`).

## 11. § 8 — Risques, hypothèses et critères d'acceptation

**Risques et mitigations**

| # | Risque | Mitigation prévue |
|---|---|---|
| R1 | Dérive des comportements | Surveillance quotidienne + réentraînement automatique (déjà démontré : PSI 0,412 capté sur `nb_tx_24h`) |
| R2 | Données synthétiques non représentatives | Validation obligatoire sur échantillon réel avant généralisation |
| R3 | Déséquilibre extrême (0,74 %) | Pondération de classes + seuil calibré ; SMOTE écarté volontairement |
| R4 | Bruit d'étiquettes (~5 %) | Métriques robustes, baselines conservatrices |
| R5 | Dépendance à l'infrastructure CI/CD | Workflows autonomes, artefacts versionnés, rapport CML dans les PR |

**Hypothèses** : le simulateur produit des comportements plausibles ; le taux de fraude reste proche de 0,7 % ; les analystes confirment les cas (boucle de vérité terrain) ; l'infrastructure conteneurisée est disponible et stable.

**Critères d'acceptation** *(tous mesurables)*

| # | Critère | Seuil | Résultat constaté | Statut |
|---|---|---|---|---|
| AC1 | Rappel fraude (jeu de test) | ≥ 0,85 | 0,939 | ✔ |
| AC2 | F1 fraude (jeu de test) | ≥ 0,80 | 0,849 | ✔ |
| AC3 | Précision fraude (jeu de test) | ≥ 0,55 | 0,775 | ✔ |
| AC4 | Suite de tests automatisés | 24 tests verts | 24/24 | ✔ |
| AC5 | Image publiée et conteneur sain | GHCR + HEALTHCHECK | livré | ✔ |
| AC6 | Détection de dérive + réentraînement automatique | démonstration end-to-end | démontré | ✔ |
| AC7 | Documentation complète (guide de démarrage, doc/) | livrée | livrée | ✔ |

---

## Décision

Tous les critères d'acceptation mesurables sont atteints par l'itération **v1.3** (RandomForest, seuil 0,20). Le projet est **autorisé à fonctionner en production** dans son périmètre actuel (données synthétiques). **Prochaine étape décisive** : confrontation du modèle à un échantillon de données réelles (R2) et mise en place de la boucle de confirmation par les analystes.
