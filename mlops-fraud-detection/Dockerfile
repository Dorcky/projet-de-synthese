# Image Docker du modèle validé + API Flask de prédiction
# (construite UNIQUEMENT si la baseline de performance est atteinte)
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=5000 \
    FRAUD_DB_PATH=/data/fraud_app.db

WORKDIR /app

# Dépendances (couche cachée pour un rebuild rapide)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Code + artefacts du modèle validé (produits par le pipeline CI)
COPY config/ config/
COPY src/ src/
COPY app/ app/
COPY scripts/ scripts/
COPY models/ models/

# Utilisateur non privilégié + volume pour la base « Data Live »
RUN useradd --create-home appuser && mkdir -p /data && chown -R appuser /data /app
USER appuser
VOLUME ["/data"]

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/health')" || exit 1

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--timeout", "120", "app.flask_app:app"]
