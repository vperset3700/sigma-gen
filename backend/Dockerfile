# ./backend/Dockerfile

# Utilise une image Python
FROM python:3.11-slim

# Créer un répertoire
WORKDIR /app

# Installer les dépendances d'abord pour profiter du cache Docker
COPY requirements.txt .
RUN pip install --default-timeout=300 --no-cache-dir -r requirements.txt

# Installation du plugin splunk pour sigma
RUN sigma plugin install splunk

# Copie le code APRÈS l'installation des dépendances
COPY . .

# Exposer le port FastAPI
EXPOSE 8000

# Lancer FastAPI
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
