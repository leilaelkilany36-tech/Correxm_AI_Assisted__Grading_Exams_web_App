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
docker run -d --name pg -e POSTGRES_PASSWORD=pass -e POSTGRES_DB=exam -p 5433:5432 postgres
docker run -d --name redis -p 6379:6379 redis
docker ps
```

`docker ps` doit afficher `pg` et `redis` avec le statut **Up**.
Le port 5433 évite un conflit avec un PostgreSQL déjà installé sur 5432
(voir « Problèmes fréquents »).

Après un redémarrage de la machine : lancer Docker Desktop, puis `docker start pg redis`.

## 3. Configuration (fichiers `.env`)

Copiez les exemples, puis remplissez-les. **Ne jamais committer un `.env`.**

```bash
cp backend/.env.example  backend/.env
cp frontend/.env.example frontend/.env
```

Valeurs à utiliser en local :

```
DATABASE_URL="postgresql://postgres:pass@localhost:5433/exam"
REDIS_URL="redis://127.0.0.1:6379"
SERVICE_URL_BACKEND="http://localhost:5000"
BETTER_AUTH_URL="http://localhost:3000"
NEXT_PUBLIC_API_URL="http://localhost:5000"
CORS_ORIGINS="http://localhost:3000"
```

Générez deux secrets aléatoires (un pour `SECRET_KEY`, un pour `BETTER_AUTH_SECRET`) :

```bash
# Windows
py -c "import secrets; print(secrets.token_urlsafe(32))"
# Linux / macOS
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

`BETTER_AUTH_SECRET` doit être **identique** dans le backend et dans le frontend.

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

1. Docker Desktop, puis `docker start pg redis`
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
| Après un redémarrage, plus de base | Les conteneurs sont arrêtés | `docker start pg redis` |

## 8. Pages en cours de développement

Les entrées Exams, Review Queue, Grades et Settings du menu menaient à des pages inexistantes
(erreur 404) ; elles sont retirées du menu tant que les pages ne sont pas livrées.