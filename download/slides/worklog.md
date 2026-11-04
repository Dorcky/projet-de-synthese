# Worklog — Deck « Détection de fraude par carte bancaire » (PPT-B, slides 6–10)

- **slide_06.html** — Porte qualité bloquante : 3 cartes de critères « exigé → obtenu » en mono vert, bandeau d'alerte rouge (pipeline échoue), et 3 cartes gouvernance (rapport CML, 24 tests pytest, traçabilité v1.1→v1.2→v1.3).
- **slide_07.html** — CI/CD en deux colonnes workflow (ci-cd.yml 6 étapes en carte accent, cd-monitor.yml cron 4 étapes), bandeau image de production et ligne finale sur l'absence d'intervention manuelle ; icône `deployed_code` absente de la police Material Icons classique, remplacée par `dns`.
- **slide_08.html** — Surveillance & drift : 3 cartes méthodes (PSI+KS, variation totale, taux de fraudes prédites — « icôe percent » corrigé en icône `percent`), règle d'alerte ≥ 2 variables en dérive, mini-table réelle (DRIFT/warning/stable en chips à pastille, AA-safe) et carte mémoire SQLite/ModelService.
- **slide_09.html** — Bento grid 3×2 : API Flask 10 routes en 2 colonnes internes (POST ambre / GET vert), validation 400, SQLite (`database` non disponible dans la police classique → icône `storage`), dashboard Next.js, et terminal « Réponse de l'API » avec JSON 5 lignes coloré sans débordement.
- **slide_10.html** — Bilan en 3 colonnes (acquis / limites assumées / perspectives) à puces sémantiques vert-rouge-ambre, puis bandeau final centré « Merci — place aux questions » avec commande de lancement en mono ambre.

Audit : les 5 slides font exactement 1280×720 sans débordement (vérifié en headless), fonts et glyphes chargés, marges 60 px, contrastes AA respectés.
