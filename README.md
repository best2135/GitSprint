<div align="center">
  <img src="docs/images/logo.svg" alt="GitSprint logo" width="112" height="112">
  <h1>GitSprint</h1>

  <p>
    <img src="https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI">
    <img src="https://img.shields.io/badge/ORM-SQLModel-00599C?logo=python&logoColor=white" alt="SQLModel">
    <img src="https://img.shields.io/badge/DB-PostgreSQL%2016-336791?logo=postgresql&logoColor=white" alt="PostgreSQL 16">
    <img src="https://img.shields.io/badge/Cache-Redis%207-DC382D?logo=redis&logoColor=white" alt="Redis 7">
    <img src="https://img.shields.io/badge/Queue-Celery%205-37814A?logo=celery&logoColor=white" alt="Celery 5">
    <img src="https://img.shields.io/badge/Web-React%20%2B%20TypeScript-149ECA?logo=react&logoColor=white" alt="React + TypeScript">
    <img src="https://img.shields.io/badge/CSS-Tailwind%20CSS-06B6D4?logo=tailwindcss&logoColor=white" alt="Tailwind CSS">
  </p>

  <p>
    <a href="#run-it-locally">Run locally</a> ·
    <a href="#capabilities">Capabilities</a> ·
    <a href="#check-a-change">Checks</a> ·
    <a href="#documentation">Docs</a>
  </p>
</div>

GitSprint is a developer-first Kanban board and sprint tracker synchronized bi-directionally with GitHub. Connected
repositories move board cards automatically as pull requests open, receive reviews, or merge, while issues and comments
created in GitSprint propagate back to GitHub through background Celery outbox tasks.

The backend pairs FastAPI, SQLModel, and PostgreSQL 16 with a Redis 7 cache-aside layer, HMAC SHA-256 webhook
verification, encrypted GitHub OAuth credentials, and Celery Beat burndown snapshots. The frontend streams live board
updates over Server-Sent Events (SSE) with optimistic drag-and-drop powered by `@dnd-kit` and TanStack Query.

## Capabilities

- **GitHub-native workflow:** repository webhooks advance Kanban cards automatically on pull request open, review, and merge events.
- **Bi-directional sync:** issue and comment edits in GitSprint sync back to GitHub Issues via durable Celery outbox tasks.
- **Cycles and burndown analytics:** plan sprints with story points and track remaining vs. ideal work through scheduled Celery Beat snapshots.
- **Live board updates:** Server-Sent Events (SSE) broadcast board mutations across connected clients, backed by targeted Redis cache invalidation.
- **Credential and webhook security:** GitHub OAuth tokens are encrypted at rest and incoming webhooks require valid HMAC SHA-256 signatures.

## Run it locally

You need Docker with Compose, [`uv`](https://docs.astral.sh/uv/) (Python 3.11+), and Node.js 20+.

1. Copy `.env.example` to `.env`, configure your local secrets, and start PostgreSQL 16 and Redis 7:

   ```bash
   cp .env.example .env
   docker compose up -d db redis
   ```

2. Install backend dependencies, run Alembic migrations, and start the FastAPI server on `http://127.0.0.1:8000`:

   ```bash
   cd backend
   uv sync
   uv run alembic upgrade head
   uv run uvicorn app.main:app --reload --port 8000
   ```

3. Start the Celery worker in a second terminal:

   ```bash
   cd backend
   uv run celery -A app.tasks.celery_app worker --loglevel=info
   ```

4. Start the React + Vite frontend in a third terminal:

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

## Check a change

```bash
# Backend lint, format, type check, and pytest suite
cd backend
uv run ruff check .
uv run ruff format --check .
uv run mypy app
SECRET_KEY="ci-test-secret-key-that-is-at-least-32-bytes-long" ENVIRONMENT="test" uv run pytest app/tests -v

# Frontend lint, type check, and production build
cd frontend
npm run lint
npx tsc --noEmit
npm run build
```

## Documentation

- [AGENTS.md](AGENTS.md): coding conventions and repository rules
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md): production Docker and FastAPI Cloud deployment guide
- [docs/phases/phase-1-foundation-auth.md](docs/phases/phase-1-foundation-auth.md): foundation, infrastructure, and authentication
- [docs/phases/phase-2-domain-models-cache.md](docs/phases/phase-2-domain-models-cache.md): domain schema, CRUD APIs, and Redis cache-aside layer
- [docs/phases/phase-3-celery-github-sync.md](docs/phases/phase-3-celery-github-sync.md): Celery background engine and bi-directional GitHub sync
- [docs/phases/phase-4-frontend-board-sse.md](docs/phases/phase-4-frontend-board-sse.md): React Kanban board, `@dnd-kit`, and real-time SSE
- [docs/phases/phase-5-testing-docker-deployment.md](docs/phases/phase-5-testing-docker-deployment.md): testing, hardening, and containerization
