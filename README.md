# Grade Flow — Guide d’installation

Grade Flow est une application web de correction d’examens assistée par IA. Le frontend Next.js gère l’interface et l’authentification. Le backend Flask traite les examens et les copies, tandis que Celery exécute les tâches de traitement en arrière-plan.

| Service | Technologie | Port local |
|---|---|---:|
| Frontend | Next.js 16, Prisma | 3000 |
| Backend | Flask, SQLAlchemy | 5000 |
| Base de données | PostgreSQL avec Docker | 5433 |
| File de tâches | Redis avec Docker | 6379 |
| Worker | Celery | — |

## 1. Prérequis

- Python 3.12 ou plus récent
- Node.js LTS
- Git
- [Bun](https://bun.sh), utilisé par le frontend
- [uv](https://docs.astral.sh/uv/), utilisé par le backend
- Docker Desktop sous Windows, ou Docker Engine sous Linux

Sous Windows, si `pip` n’est pas reconnu, essayez `py -m pip`. Après l’installation de `uv`, ouvrez un nouveau terminal si la commande n’est pas reconnue.

## 2. Démarrer PostgreSQL et Redis

À la racine du dépôt :

```bash
docker compose up -d db redis
docker compose ps
```

Vérifiez que les services `db` et `redis` sont démarrés. PostgreSQL est accessible sur le port `5433` de votre machine ; le port `5432` est utilisé à l’intérieur du conteneur.

Après un redémarrage de la machine, démarrez Docker Desktop, puis exécutez :

```bash
docker compose start db redis
```

## 3. Configurer les fichiers d’environnement

Copiez les fichiers d’exemple.

PowerShell :

```powershell
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env
```

Linux ou macOS :

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Dans `backend/.env`, vérifiez les paramètres locaux :

```dotenv
DATABASE_URL="postgresql://postgres:postgres@localhost:5433/gradeflow"
REDIS_URL="redis://127.0.0.1:6379"
SERVICE_URL_BACKEND="http://localhost:5000"
BETTER_AUTH_URL="http://localhost:3000"
CORS_ORIGINS="http://localhost:3000,http://127.0.0.1:3000,http://192.168.56.1:3000"
SECRET_KEY="remplacez-par-un-secret-aleatoire"
```

Dans `frontend/.env`, vérifiez :

```dotenv
DATABASE_URL="postgresql://postgres:postgres@localhost:5433/gradeflow"
NEXT_PUBLIC_API_URL="http://localhost:5000"
BETTER_AUTH_URL="http://localhost:3000"
BETTER_AUTH_SECRET="remplacez-par-un-secret-aleatoire-d-au-moins-32-caracteres"
BETTER_AUTH_TRUSTED_ORIGINS="http://localhost:3000,http://127.0.0.1:3000,http://192.168.56.1:3000"
```

Générez deux secrets aléatoires différents, l’un pour `SECRET_KEY` et l’autre pour `BETTER_AUTH_SECRET` :

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Sous Windows, vous pouvez aussi utiliser :

```powershell
py -c "import secrets; print(secrets.token_urlsafe(32))"
```

Le traitement LLM et l’OCR distant nécessitent une clé API dans `backend/.env`. Exemple avec Groq :

```dotenv
LLM_BASE_URL="https://api.groq.com/openai/v1"
LLM_API_KEY="votre-cle-api"
LLM_MODEL="modele-texte-compatible"

OCR_BASE_URL="https://api.groq.com/openai/v1"
OCR_API_KEY=""
OCR_MODEL="modele-vision-compatible"
```

`OCR_API_KEY` peut rester vide si l’OCR utilise la même clé que le LLM. Choisissez un modèle OCR compatible avec les images et vérifiez que les modèles sont toujours disponibles chez votre fournisseur. 

## 4. Installer et démarrer le frontend

Dans un terminal :

```bash
cd frontend
bun install --frozen-lockfile
bun run db:push
bun run db:seed
bun run dev
```

L’application sera disponible sur [http://localhost:3000](http://localhost:3000).

Le script `bun run db:seed` crée des comptes et des données de démonstration. Ils sont réservés au développement local ; consultez `frontend/lib/seed.ts` pour les identifiants et ne réutilisez pas ces mots de passe dans un environnement partagé ou public.

## 5. Installer et démarrer le backend

Dans un deuxième terminal :

```bash
cd backend
uv sync --frozen
uv run flask --app main run --host 0.0.0.0 --port 5000
```

Vérifiez l’API sur [http://localhost:5000/health](http://localhost:5000/health). La réponse doit indiquer `"database": "connected"`.

## 6. Démarrer le worker Celery

Dans un troisième terminal :

```bash
cd backend
uv run celery -A celery_worker.celery worker --loglevel=info --pool=solo
```

Le mode `--pool=solo` est nécessaire sous Windows. Gardez ce terminal ouvert pour que les tâches de traitement des copies soient exécutées.

## 7. Ordre de démarrage quotidien

1. Démarrez Docker Desktop.
2. À la racine du dépôt, lancez `docker compose start db redis`.
3. Démarrez le backend (section 5).
4. Démarrez le worker Celery (section 6).
5. Démarrez le frontend (section 4).

## 8. Vérifier le projet

Tests backend :

```bash
cd backend
uv run pytest -q
```

Vérifications frontend :

```bash
cd frontend
bun run typecheck
bun run lint
bun run build
```

Le benchmark OCR fourni utilise des cas synthétiques et ne mesure pas les sorties de modèles réels. Pour le lancer :

```bash
cd backend
uv run python -m app.pipeline.benchmark
```

## 9. Problèmes fréquents

| Symptôme | Cause possible | Solution |
|---|---|---|
| `P1000 Authentication failed` | URL de connexion ou port PostgreSQL incorrect | Vérifiez `DATABASE_URL` dans les deux fichiers `.env` et utilisez le port `5433`. |
| `/health` indique `"database": "unavailable"` | PostgreSQL est arrêté ou l’URL de base est incorrecte | Vérifiez `docker compose ps`, puis le port et les identifiants dans `backend/.env`. |
| `uv` n’est pas reconnu | `uv` n’est pas installé ou n’est pas dans le PATH | Installez `uv`, ouvrez un nouveau terminal et vérifiez la commande `uv --version`. |
| Le frontend ne reçoit pas de réponse de l’API | Backend arrêté ou URL incorrecte | Démarrez Flask et vérifiez `NEXT_PUBLIC_API_URL` dans `frontend/.env`. |
| Erreur Better Auth indiquant une origine invalide | L’origine du navigateur n’est pas autorisée | Ajoutez cette origine dans `BETTER_AUTH_TRUSTED_ORIGINS` et `CORS_ORIGINS`, puis redémarrez les services. |
| Une copie reste en traitement | Worker Celery arrêté ou Redis indisponible | Vérifiez le terminal du worker et l’état du service Redis. |
| Erreur d’API ou de modèle pendant le traitement | Clé invalide, modèle indisponible ou modèle OCR sans vision | Vérifiez `LLM_API_KEY`, `LLM_MODEL`, `OCR_MODEL` et leur disponibilité chez le fournisseur. |
| Erreur Prisma pendant `db:push` | Dépendances frontend absentes ou configuration DB incorrecte | Depuis `frontend`, lancez `bun install --frozen-lockfile`, vérifiez `.env`, puis `bun run db:push`. |
| La base est arrêtée après un redémarrage | Conteneurs Docker arrêtés | Démarrez Docker Desktop, puis lancez `docker compose start db redis`. |
