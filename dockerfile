# Image légère Python
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Outils système minimaux (build + runtime)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Dépendances
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Code
COPY . .

# DB par défaut dans /app (relative)
ENV DATABASE_URL=sqlite:///./dev.db

# Pour le token CLI si jamais tu l’utilises dans le conteneur
ENV HOME=/home/appuser
RUN useradd -m appuser && chown -R appuser:appuser /app /home/appuser
USER appuser

# Petit entrypoint : applique les migrations puis exécute la commande
ENTRYPOINT ["bash", "-lc", "alembic upgrade head && exec \"$@\"", "--"]
# Commande par défaut : montre l’aide
CMD ["python", "-m", "epic_events", "--help"]
