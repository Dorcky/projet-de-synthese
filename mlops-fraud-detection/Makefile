# =====================================================================
# Projet MLOps — Détection de fraude sur cartes bancaires
# =====================================================================
.PHONY: help pipeline app test drift performance docker-build docker-run clean

help:
	@echo "make pipeline      — pipeline complet (données → modèle → rapport CML)"
	@echo "make app           — démarre l'interface Flask (http://localhost:5000)"
	@echo "make test          — tests unitaires pytest"
	@echo "make drift         — analyse du Data Drift sur les requêtes stockées"
	@echo "make performance   — suivi de performance sur les labels réels"
	@echo "make docker-build  — construit l'image Docker (modèle + Flask)"
	@echo "make docker-run    — exécute le conteneur sur le port 5000"
	@echo "make clean         — supprime artefacts générés et cache"

pipeline:
	python scripts/run_pipeline.py

app:
	python app/flask_app.py

test:
	pytest tests/ -q

drift:
	python scripts/check_drift.py

performance:
	python scripts/monitor_performance.py

docker-build:
	docker build -t fraud-detector:latest .

docker-run:
	docker run --rm -p 5000:5000 -v fraud-db:/data fraud-detector:latest

clean:
	rm -rf __pycache__ .pytest_cache src/**/__pycache__ app/__pycache__
	rm -f data/raw/*.csv data/processed/*.npy reports/*.json db/*.db
