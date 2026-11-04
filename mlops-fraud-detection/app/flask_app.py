"""Point d'entrée de l'application Flask (UI + API de prédiction).

Local   : python app/flask_app.py
Docker  : gunicorn -b 0.0.0.0:5000 app.flask_app:app  (cf. Dockerfile)
"""
from __future__ import annotations

import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
