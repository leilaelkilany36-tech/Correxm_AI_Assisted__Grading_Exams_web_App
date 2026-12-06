# Correxm (formerly Grade Flow) — Installation Guide

Correxm is an AI-assisted web application for grading exams. The Next.js frontend handles the interface and authentication. The Flask backend manages exams and submissions, while Celery runs processing tasks in the background.

| Service | Technology | Local port |
|---|---|---:|
| Frontend | Next.js 16, Prisma | 3000 |
| Backend | Flask, SQLAlchemy | 5000 |
| Database | PostgreSQL with Docker | 5433 |
| Task queue | Redis with Docker | 6379 |
| Worker | Celery | — |

## 1. Prerequisites

- Python 3.12 or later
- Node.js LTS
- Git
- [Bun](https://bun.sh), used by the frontend
- [uv](https://docs.astral.sh/uv/), used by the backend
- Docker Desktop on Windows, or Docker Engine on Linux

On Windows, if `pip` is not recognized, try `py -m pip`. After installing `uv`, open a new terminal if the command is not recognized.

## 2. Start PostgreSQL and Redis

From the repository root:

```bash
docker compose up -d db redis
docker compose ps
```

Make sure the `db` and `redis` services are running. PostgreSQL is accessible on port `5433` on your machine; port `5432` is used inside the container.

After restarting your machine, start Docker Desktop and then run:

```bash
docker compose start db redis
```

## 3. Configure the environment files

Copy the example files.

PowerShell:

```powershell
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env
```

Linux or macOS:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

In `backend/.env`, check the local settings:

```dotenv
DATABASE_URL="postgresql://postgres:postgres@localhost:5433/gradeflow"
REDIS_URL="redis://127.0.0.1:6379"
SERVICE_URL_BACKEND="http://localhost:5000"
BETTER_AUTH_URL="http://localhost:3000"
CORS_ORIGINS="http://localhost:3000,http://127.0.0.1:3000,http://192.168.56.1:3000"
SECRET_KEY="replace-with-a-random-secret"
```

In `frontend/.env`, check the following settings:

```dotenv
DATABASE_URL="postgresql://postgres:postgres@localhost:5433/gradeflow"
NEXT_PUBLIC_API_URL="http://localhost:5000"
BETTER_AUTH_URL="http://localhost:3000"
BETTER_AUTH_SECRET="replace-with-a-random-secret-of-at-least-32-characters"
BETTER_AUTH_TRUSTED_ORIGINS="http://localhost:3000,http://127.0.0.1:3000,http://192.168.56.1:3000"
```

Generate two different random secrets: one for `SECRET_KEY` and another for `BETTER_AUTH_SECRET`:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

On Windows, you can also use:

```powershell
py -c "import secrets; print(secrets.token_urlsafe(32))"
```

LLM processing and remote OCR require an API key in `backend/.env`. Example using Groq:

```dotenv
LLM_BASE_URL="https://api.groq.com/openai/v1"
LLM_API_KEY="your-api-key"
LLM_MODEL="compatible-text-model"

OCR_BASE_URL="https://api.groq.com/openai/v1"
OCR_API_KEY=""
OCR_MODEL="compatible-vision-model"
```

`OCR_API_KEY` can be left empty if OCR uses the same key as the LLM. Choose an OCR model that supports images, and check that the models are still available from your provider.

## 4. Install and start the frontend

In a terminal:

```bash
cd frontend
bun install --frozen-lockfile
bun run db:push
bun run db:seed
bun run dev
```

The application will be available at [http://localhost:3000](http://localhost:3000).

The `bun run db:seed` script creates demo accounts and data. These are for local development only. See `frontend/lib/seed.ts` for the credentials, and do not reuse these passwords in a shared or public environment.

## 5. Install and start the backend

In a second terminal:

```bash
cd backend
uv sync --frozen
uv run flask --app main run --host 0.0.0.0 --port 5000
```

Check the API at [http://localhost:5000/health](http://localhost:5000/health). The response should include `"database": "connected"`.

## 6. Start the Celery worker

In a third terminal:

```bash
cd backend
uv run celery -A celery_worker.celery worker --loglevel=info --pool=solo
```

The `--pool=solo` option is required on Windows. Keep this terminal open so submission processing tasks can run.

## 7. Daily startup order

1. Start Docker Desktop.
2. From the repository root, run `docker compose start db redis`.
3. Start the backend (section 5).
4. Start the Celery worker (section 6).
5. Start the frontend (section 4).

## 8. Verify the project

Backend tests:

```bash
cd backend
uv run pytest -q
```

Frontend checks:

```bash
cd frontend
bun run typecheck
bun run lint
bun run build
```

The included OCR benchmark uses synthetic cases and does not measure real model outputs. To run it:

```bash
cd backend
uv run python -m app.pipeline.benchmark
```

## 9. Common issues

| Symptom | Possible cause | Solution |
|---|---|---|
| `P1000 Authentication failed` | Incorrect connection URL or PostgreSQL port | Check `DATABASE_URL` in both `.env` files and use port `5433`. |
| `/health` reports `"database": "unavailable"` | PostgreSQL is stopped or the database URL is incorrect | Check `docker compose ps`, then verify the port and credentials in `backend/.env`. |
| `uv` is not recognized | `uv` is not installed or is not on your PATH | Install `uv`, open a new terminal, and check with `uv --version`. |
| The frontend gets no response from the API | The backend is stopped or the URL is incorrect | Start Flask and check `NEXT_PUBLIC_API_URL` in `frontend/.env`. |
| Better Auth reports an invalid origin | The browser origin is not allowed | Add the origin to `BETTER_AUTH_TRUSTED_ORIGINS` and `CORS_ORIGINS`, then restart the services. |
| A submission remains in processing | The Celery worker is stopped or Redis is unavailable | Check the worker terminal and the Redis service status. |
| An API or model error occurs during processing | The key is invalid, the model is unavailable, or the OCR model does not support vision | Check `LLM_API_KEY`, `LLM_MODEL`, `OCR_MODEL`, and their availability with your provider. |
| A Prisma error occurs during `db:push` | Frontend dependencies are missing or the database configuration is incorrect | From `frontend`, run `bun install --frozen-lockfile`, check `.env`, then run `bun run db:push`. |
| The database is stopped after a restart | The Docker containers are stopped | Start Docker Desktop, then run `docker compose start db redis`. |
