# Correxm (ex-GradeFlow) — Guide d'installation

Application web de correction assistée par IA : le frontend (Next.js) gère l'interface et
l'authentification, le backend (Flask) gère les examens, les copies et les tâches IA (Celery).

| Service | Technologie | Port |
|---|---|---|
| Frontend | Next.js 16 + Prisma | 3000 |
| Backend | Flask + SQLAlchemy | 5000 |
| Base de données | PostgreSQL (Docker) | 5433 |
| File de tâches | Redis (Docker) | 6379 |
| Worker | Celery | — |

## 1. Prérequis

- Python 3.12 ou plus, Node.js (LTS), Git
- [Bun](https://bun.sh) (gestionnaire du frontend : il respecte `bun.lock`)
- [uv](https://docs.astral.sh/uv/) (gestionnaire du backend : `pip install uv`)
- Docker Desktop (Windows) ou Docker Engine (Linux)

> Windows : si `pip` n'est pas reconnu, utilisez `py -m pip`. Dans ce cas, écrivez `py -m uv`
> à la place de `uv` dans toutes les commandes ci-dessous.

## 2. Base de données et Redis

```bash
docker compose up -d db redis
docker compose ps
```

`docker compose ps` doit afficher PostgreSQL et Redis avec le statut **Up**.
Le port 5433 évite un conflit avec un PostgreSQL déjà installé sur 5432.

Après un redémarrage de la machine : lancer Docker Desktop, puis `docker compose start db redis`.

## 3. Configuration (fichiers `.env`)

Copiez les exemples, puis remplissez-les. **Ne jamais committer un `.env`.**

```bash
cp backend/.env.example  backend/.env
cp frontend/.env.example frontend/.env
```

Valeurs à utiliser en local :

```
DATABASE_URL="postgresql://postgres:postgres@localhost:5433/gradeflow"
REDIS_URL="redis://127.0.0.1:6379"
SERVICE_URL_BACKEND="http://localhost:5000"
BETTER_AUTH_URL="http://localhost:3000"
NEXT_PUBLIC_API_URL="http://localhost:5000"
CORS_ORIGINS="http://localhost:3000,http://127.0.0.1:3000,http://192.168.56.1:3000"
```

Générez deux secrets aléatoires (un pour `SECRET_KEY`, un pour `BETTER_AUTH_SECRET`) :

```bash
# Windows
py -c "import secrets; print(secrets.token_urlsafe(32))"
# Linux / macOS
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

`SECRET_KEY` protège le backend Flask et `BETTER_AUTH_SECRET` protège Better Auth dans le frontend. Générez deux valeurs aléatoires différentes, puis renseignez chacune dans le fichier `.env` correspondant. Ne partagez pas `BETTER_AUTH_SECRET` avec le backend : celui-ci vérifie les jetons avec le JWKS exposé par Better Auth.

## 4. Frontend

```bash
cd frontend
bun install --frozen-lockfile   # versions exactes de bun.lock
bun run db:push                 # crée les tables dans PostgreSQL
bun run db:seed                 # crée les comptes et les classes de démonstration
bun run dev                     # http://localhost:3000
```

Sans Bun, le script de données peut être lancé avec `npx tsx lib/seed.ts`.
Les comptes de démonstration sont définis dans `frontend/lib/seed.ts`.

## 5. Backend

Dans un deuxième terminal :

```bash
cd backend
uv sync
uv run flask --app main run --port 5000
```

Vérification : http://localhost:5000/health doit répondre `"database": "connected"`.

Dans un troisième terminal, le worker des tâches IA :

```bash
cd backend
uv run celery -A celery_worker.celery worker --loglevel=info --pool=solo
```

(`--pool=solo` est nécessaire sous Windows.)

## 6. Ordre de démarrage au quotidien

1. Docker Desktop, puis `docker compose start db redis`
2. Frontend : `bun run dev`
3. Backend : `uv run flask --app main run --port 5000`
4. Worker : commande Celery ci-dessus

## 7. Problèmes fréquents

| Symptôme | Cause | Solution |
|---|---|---|
| `Error: P1000 Authentication failed` | Un autre PostgreSQL occupe le port 5432 (`netstat -ano \| findstr :5432` montre deux processus) | Utiliser le port 5433 (section 2) et le mettre dans les deux `.env` |
| `/health` renvoie 404 | Flask lancé sans `--app main` | `uv run flask --app main run --port 5000` |
| `SCHEMA_MISMATCH … jwks.alg / jwks.crv` au seed | Dépendances installées sans respecter `bun.lock` (Better Auth plus récent) | `bun install --frozen-lockfile`, ou ajouter les champs `alg` et `crv` au modèle `Jwks`, puis `bun run db:push` et `bun run db:generate` |
| `pip` ou `uv` non reconnu (Windows) | Python non ajouté au PATH | `py -m pip install uv`, puis `py -m uv …` |
| La page reste en chargement (squelettes gris) | Le backend n'est pas lancé | Démarrer le backend (section 5) |
| Un examen reste à 0 question | Le worker Celery ne tourne pas, ou le moteur IA n'est pas configuré | Lancer le worker et consulter ses journaux |
| Après un redémarrage, plus de base | Les conteneurs sont arrêtés | `docker compose start db redis` |

## 8. Pages en cours de développement

Les entrées Exams, Review Queue, Grades et Settings du menu menaient à des pages inexistantes
(erreur 404) ; elles sont retirées du menu tant que les pages ne sont pas livrées.
