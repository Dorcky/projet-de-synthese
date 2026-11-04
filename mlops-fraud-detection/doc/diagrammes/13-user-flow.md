# 13 — User Flow (flux utilisateur)

> **Catégorie : conception UI/UX** — représente les **chemins empruntés par
> l'utilisateur** entre les écrans et les fonctionnalités, avec les points
> de branchement.

## Objectif

Cartographier le **chemin cliquable** de l'utilisateur sur l'interface
Flask : arrivée → saisie → validation (boucle de correction) → verdict →
action métier → fin, en distinguant visuellement les écrans, les
décisions et les deux issues possibles du verdict.

## Diagramme

![User Flow](images/13-user-flow.png)

```mermaid
flowchart TB
    start(["Arrivée sur l'application"])
    home["Page d'accueil —<br>formulaire de transaction<br>(version du modèle dans l'en-tête)"]
    fill["Renseigner les 12 champs<br>(valeurs d'exemple pré-remplies)"]
    submit["Cliquer « Analyser la transaction »"]
    check{"Validation des entrées"}
    errors["Encadré orange —<br>erreurs listées en clair"]
    result{"Verdict du modèle"}
    fraud["Badge rouge —<br>« Transaction FRAUDULEUSE »<br>+ probabilité % + seuil"]
    legit["Badge vert —<br>« Transaction LÉGITIME »<br>+ probabilité % + seuil"]
    action_fraud["Ouvrir une alerte —<br>revue manuelle, opposition"]
    action_legit["Autoriser la transaction"]
    enduser(["Fin — la prédiction est<br>enregistrée en base Data Live"])

    start --> home --> fill --> submit --> check
    check -- "erreurs" --> errors --> fill
    check -- "valide" --> result
    result -- "fraude" --> fraud --> action_fraud --> enduser
    result -- "légitime" --> legit --> action_legit --> enduser

    classDef startEnd fill:#F0FDFA,stroke:#0F766E,stroke-width:2px,color:#1E293B
    classDef screen fill:#F8FAFC,stroke:#64748B,stroke-width:1.5px,color:#1E293B
    classDef decision fill:#FFF7ED,stroke:#D97706,stroke-width:2px,color:#1E293B
    classDef fraudNode fill:#FEF2F2,stroke:#DC2626,stroke-width:2px,color:#7F1D1D
    classDef okNode fill:#F0FDF4,stroke:#059669,stroke-width:2px,color:#064E3B

    class start,enduser startEnd
    class home,fill,submit,errors,action_fraud,action_legit screen
    class check,result decision
    class fraud fraudNode
    class legit okNode
```

## Lecture

- **Boucle de correction** : en cas d'erreur de validation, l'utilisateur
  est renvoyé à la saisie (`errors → fill`) sans perdre son contexte — les
  erreurs sont listées champ par champ au-dessus du formulaire ;
- **Branchement du verdict** : une seule décision métier (`Verdict du
  modèle`) donne naissance aux deux issues, chacune avec son écran de
  confirmation coloré (rouge/vert) ;
- **Convergence obligatoire** : quelle que soit l'issue, la prédiction est
  enregistrée en base « Data Live » (nœud de fin) — le suivi de drift et de
  performance n'a pas de point aveugle ;
- les **routes équivalentes par API** (`POST /api/predict`) suivent le même
  flux sans les écrans : validation → prédiction → journalisation → JSON.

## Correspondance écran ↔ code

| Nœud du flux | Élément d'interface | Route |
|---|---|---|
| Page d'accueil | `templates/index.html` (formulaire) | `GET /` |
| Analyse | bouton du formulaire | `POST /predict` |
| Encadré erreurs | bloc `{% if errors %}` | (même page, code 400) |
| Badge + jauge | bloc `{% if result %}` | (même page, code 200) |
| API équivalente | JSON `{"prediction", "fraud_probability", "threshold"}` | `POST /api/predict` |
