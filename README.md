# EpicEvents – Backend CRM sécurisé (Python / FastAPI / CLI)

EpicEvents est un mini-CRM (Customer Relationship Management) pour une société d’événementiel.  
Le projet fournit :

- une **API REST** (FastAPI) pour gérer :
  - les collaborateurs (users),
  - les clients (clients),
  - les contrats (contracts),
  - les événements (events) ;
- une **interface en ligne de commande (CLI)**, basée sur **Click** et **Rich**, pour les utilisateurs internes ;
- une **journalisation centralisée** avec **Sentry** ;
- une exécution locale classique (`uvicorn`) ou via **Docker**.

Ce dépôt correspond au projet 11 “Développez une architecture back-end sécurisée avec Python et SQL” (OpenClassrooms).

---

## 1. Architecture technique

- **Langage** : Python 3.12
- **API** : FastAPI
- **CLI** : Click (gestion des commandes) + Rich (affichage enrichi)
- **ORM (Object Relational Mapper)** : SQLAlchemy 2.x
- **Migrations** : Alembic
- **Base de données** :
  - Dev : SQLite (`dev.db`)
  - Prod : PostgreSQL (via `DATABASE_URL`)
- **Sécurité** :
  - Authentification JWT (JSON Web Token)
  - Rôles / départements : MANAGEMENT, SALES, SUPPORT
- **Observabilité** :
  - Logging structuré
- **Journalisation & erreurs** :
  - Intégration Sentry (erreurs + événements métier)
- **Conteneurisation** :
  - Dockerfile + `docker compose` pour lancer l’API

---

## 2. Prérequis

- Python 3.12 installé
- [pip](https://pip.pypa.io/) et [venv](https://docs.python.org/3/library/venv.html)
- (Optionnel) [Docker Desktop](https://www.docker.com/products/docker-desktop/) pour l’exécution en conteneur
- (Optionnel) Compte [sentry.io](https://sentry.io/) pour la journalisation distante

---

## 3. Installation en développement

Dans le dossier du projet (`epic_events`) :

```bash
# 1) Créer et activer l'environnement virtuel
python -m venv .venv

# PowerShell
. .\.venv\Scripts\Activate.ps1

# Git Bash
source .venv/Scripts/activate

# 2) Installer les dépendances
pip install -r requirements.txt

# 3) Créer le fichier .env (variables d'environnement)
cp .env.example .env   # sous Git Bash
# ou copier .env.example -> .env à la main sous Windows

# 4) Initialiser la base de données
alembic upgrade head

# 5) (Optionnel) Seed de données de démonstration
python -m epic_events dev seed
```

Le fichier `.env` permet de configurer notamment :

- `DATABASE_URL` (SQLite ou PostgreSQL)
- `ENV` (development / production)
- `SENTRY_DSN` (laisser vide si Sentry n’est pas configuré)

---

## 4. Lancer l’API

### 4.1. En local (uvicorn)

```bash
# Depuis la racine du projet, venv activé
python -m uvicorn epic_events.app:app --host 0.0.0.0 --port 8000 --reload
```

L’API sera disponible sur :

- Health check : http://127.0.0.1:8000/healthz  
- Documentation Swagger UI : http://127.0.0.1:8000/docs  
- OpenAPI JSON : http://127.0.0.1:8000/openapi.json  

### 4.2. Avec Docker

```bash
# Construction de l'image
docker compose build

# Lancement du container API
docker compose up
```

L’API est exposée sur le port **8000** de la machine hôte :

- http://127.0.0.1:8000/docs

---

## 5. Interface en ligne de commande (CLI)

La CLI est le principal “front” pour les utilisateurs internes.  
Elle est construite avec **Click** (parsing des commandes / options) et **Rich** (affichage).

Afficher l’aide globale :

```bash
python -m epic_events --help
```

Commandes principales :

- `auth` : login / logout
- `user` : gestion des collaborateurs
- `client` : gestion des clients
- `contract` : gestion des contrats
- `event` : gestion des événements
- `dev` : outils de développement (seed de données)
- `check` : vérifie le démarrage de l’application

### 5.1. Authentification via la CLI

```bash
# Connexion de l’admin
python -m epic_events auth login \
  --email admin@example.com \
  --password "ChangeMe42"
```

Le token JWT est stocké dans un fichier local (par ex. `C:\Users\<user>\.epic_events\token.json`)  
et réutilisé automatiquement par les autres commandes CLI.

### 5.2. Gestion des utilisateurs (exemples)

```bash
# Aide
python -m epic_events user --help
python -m epic_events user create --help

# Création d’un utilisateur
python -m epic_events user create
# (le programme pose les questions en interactif : email, name, department, password)

# Mise à jour d’un utilisateur
python -m epic_events user update 2 \
  --department SUPPORT \
  --set-active
```

Des principes similaires s’appliquent à :

- `python -m epic_events client ...`
- `python -m epic_events contract ...`
- `python -m epic_events event ...`

---

## 6. Utilisation de l’API en HTTP

Après avoir lancé l’API (local ou Docker) :

### 6.1. Authentification

Exemple avec PowerShell :

```powershell
$API  = "http://127.0.0.1:8000"

$body = @{
    email    = "admin@example.com"
    password = "ChangeMe42"
} | ConvertTo-Json

$resp  = iwr "$API/auth/login" -Method POST -ContentType "application/json" -Body $body
$TOKEN = ($resp.Content | ConvertFrom-Json).access_token
"Token = $TOKEN"
```

### 6.2. Lecture des données

```powershell
# Utilisateurs
(iwr "$API/users" -Headers @{ Authorization = "Bearer $TOKEN" }).Content |
  ConvertFrom-Json

# Clients
(iwr "$API/clients" -Headers @{ Authorization = "Bearer $TOKEN" }).Content |
  ConvertFrom-Json

# Contrats
(iwr "$API/contracts" -Headers @{ Authorization = "Bearer $TOKEN" }).Content |
  ConvertFrom-Json

# Événements
(iwr "$API/events" -Headers @{ Authorization = "Bearer $TOKEN" }).Content |
  ConvertFrom-Json
```

### 6.3. Règles métier (exemples)

- **Impossible de créer un event sur un contrat non signé** ;
- **Un contrat ne peut avoir qu’un seul event**.

Ces règles sont implémentées :

- au niveau du service métier (levée d’erreur HTTP 400) ;
- au niveau de la base de données (contrainte d’unicité sur `events.contract_id`).

---

## 7. Base de données & migrations

- Par défaut, la BDD est un fichier SQLite `dev.db` dans le dossier projet.
- Pour PostgreSQL, il suffit de modifier `DATABASE_URL` dans `.env`.

### 7.1. Migrations avec Alembic

```bash
# Générer une nouvelle migration à partir des modèles
alembic revision --autogenerate -m "message descriptif"

# Appliquer toutes les migrations
alembic upgrade head
```

---

## 8. Journalisation & Sentry

L’intégration Sentry est centralisée dans `epic_events/telemetry/sentry.py`.

- La fonction `init_sentry(dsn)` lit le DSN Sentry (par défaut depuis les settings) et appelle `sentry_sdk.init(...)`.
- Cette fonction est appelée :
  - au démarrage de la CLI (`epic_events/cli/main.py`) ;
  - au démarrage de l’API (`init_app_deps`).

Comportement :

- **Exceptions non gérées** :
  - automatiquement capturées et envoyées à Sentry (stack trace complète).
- **Événements métier (exemples)** :
  - création / modification d’un collaborateur ;
  - signature d’un contrat.

Ces actions sont journalisées avec `sentry_sdk.capture_message` et des **tags** / contextes dédiés (`event=user.created`, `event=contract.signed`, etc.), de manière à pouvoir les filtrer dans le dashboard Sentry.

Les clés sensibles (DSN) restent dans `.env` et ne sont jamais codées en dur.

---

## 9. Qualité, tests & hooks

### 9.1. Tests

```bash
pytest
# ou avec couverture
pytest --cov=epic_events
```

### 9.2. Qualité de code

```bash
black .
flake8
mypy .
```

### 9.3. Hooks pre-commit

```bash
pre-commit install
pre-commit run --all-files
```

Les hooks vérifient automatiquement formatage et qualité avant chaque commit.

---

## 10. Structure de projet (simplifiée)

```text
epic_events/
├─ epic_events/
│  ├─ api/          # Routers FastAPI (auth, users, clients, contracts, events)
│  ├─ cli/          # CLI Click/Rich (auth, user, client, contract, event, dev)
│  ├─ core/         # Settings, logging, configuration
│  ├─ models/       # Modèles SQLAlchemy
│  ├─ telemetry/    # Intégration Sentry
│  ├─ app.py        # Application FastAPI
│  └─ __main__.py   # Entrée CLI: python -m epic_events
├─ alembic/         # Scripts de migrations
├─ alembic.ini
├─ Dockerfile
├─ docker-compose.yml (ou compose.yaml)
├─ requirements.txt
├─ .env.example
└─ README.md
```

---

## 11. Améliorations possibles

- Renforcement des tests de bout en bout (CLI + API).
- Passage à PostgreSQL en environnement de démonstration.
- Dashboard admin web léger pour les utilisateurs non techniques.
- Ajout de métriques (Prometheus / Grafana) en complément de Sentry.
