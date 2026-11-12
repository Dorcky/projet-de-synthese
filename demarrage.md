###  Lancer le Backend Flask (Terminal 1)

Ouvrez une **première** fenêtre de terminal et exécutez ces commandes :

```cmd
cd F:\projet-de-synthese\mlops-fraud-detection
venv\Scripts\activate
python -m flask --app app.flask_app run --port 5000 --debug
```

✅ **Succès attendu** : Vous devriez voir `Running on http://127.0.0.1:5000` et plus d'erreur `_RemainderColsList`.\
*(Laissez cette fenêtre ouverte, elle fait tourner le serveur).*

---

### Lancer le Frontend Next.js (Terminal 2)

Ouvrez une **deuxième** fenêtre de terminal (ne fermez pas la première) et exécutez ces commandes :

```cmd
cd F:\projet-de-synthese
npm run dev
```

✅ **Succès attendu** : Vous devriez voir `Local: http://localhost:3000` et `Ready in Xs`.\
*(Laissez cette fenêtre ouverte également).*