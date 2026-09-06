# 🚀 GitSprint

> **The GitHub-Native Jira & Linear Alternative.**
> A modern, lightning-fast project management and sprint tracking platform that unifies GitHub repositories, issues, pull requests, and automated Kanban boards into an effortless developer workflow.

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![SQLModel](https://img.shields.io/badge/SQLModel-0.0.22+-00599C.svg?logo=python&logoColor=white)](https://sqlmodel.tiangolo.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791.svg?logo=postgresql&logoColor=white)](https://www.postgresql.org)
[![Redis](https://img.shields.io/badge/Redis-7-DC382D.svg?logo=redis&logoColor=white)](https://redis.io)
[![Celery](https://img.shields.io/badge/Celery-5.4+-37814A.svg?logo=celery&logoColor=white)](https://docs.celeryq.dev)
[![React](https://img.shields.io/badge/React-18/19-61DAFB.svg?logo=react&logoColor=black)](https://react.dev)
[![Tailwind CSS](https://img.shields.io/badge/TailwindCSS-v3/v4-06B6D4.svg?logo=tailwindcss&logoColor=white)](https://tailwindcss.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## ✨ Features

- **GitHub-Native Workflow**: Connect repositories directly. When pull requests open, receive reviews, or merge, your Kanban cards move automatically across columns.
- **Bi-Directional Sync**: Create or edit issues and comments in GitSprint, and they sync directly to GitHub Issues via background Celery outbox tasks.
- **Cycles & Sprint Burndown**: Plan sprints with story points and track remaining vs. ideal progress with automated Celery Beat snapshot analytics and Recharts visualizations.
- **Fluid Drag-and-Drop**: Built on `@dnd-kit` with optimistic UI updates for zero latency.
- **Live Multi-User Updates**: Powered by FastAPI Server-Sent Events (SSE) and Redis Pub/Sub for real-time board updates.
- **Redis Cache-Aside**: High-frequency board queries are cached with targeted invalidation on issue mutations.
- **Rate-Limited Security**: Protected by `slowapi` rate limiting, constant-time HMAC SHA-256 webhook validation, and Fernet encryption for GitHub OAuth tokens at rest.

---

## 🛠️ Tech Stack

### Backend
- **Language**: 100% Python (no other backend languages).
- **Framework**: [FastAPI](https://fastapi.tiangolo.com) with modular `APIRouter()` structure.
- **ORM & Validation**: [SQLModel](https://sqlmodel.tiangolo.com) (SQLAlchemy + Pydantic v2).
- **Migrations**: [Alembic](https://alembic.sqlalchemy.org).
- **Primary Database**: PostgreSQL 16.
- **Background Tasks**: Celery + Celery Beat with Redis 7 broker.
- **Caching & Rate Limiting**: Redis 7 cache-aside + `slowapi`.
- **Package Management**: [`uv`](https://docs.astral.sh/uv/) exclusively.
- **Linting & Typing**: [Ruff](https://astral.sh/ruff) + [mypy](https://mypy-lang.org) (strict mode).

### Frontend
- **Framework**: React 18/19 with [Vite](https://vitejs.dev) and TypeScript.
- **Component UI**: [shadcn/ui](https://ui.shadcn.com) primitives + Tailwind CSS.
- **Drag and Drop**: [`@dnd-kit`](https://dndkit.com).
- **Server State**: [`@tanstack/react-query`](https://tanstack.com/query).
- **Data Visualization**: [`recharts`](https://recharts.org).

---

## 🗺️ Project Roadmap & Phase Documentation

Detailed specifications are organized into 5 milestone phases:

1. [**Phase 1: Foundation, Infrastructure & Core Authentication**](file:///docs/phases/phase-1-foundation-auth.md)
   - Docker Compose, `uv` configuration, SQLModel User/Account schemas, Alembic migrations, GitHub OAuth + JWT, and Fernet token encryption.
2. [**Phase 2: Domain Schema, CRUD APIs & Redis Cache-Aside Layer**](file:///docs/phases/phase-2-domain-models-cache.md)
   - Workspaces, Projects, Workflow Columns, Epics, Sprints, Issues, Subtasks, `slowapi` rate limiting, and Redis board caching.
3. [**Phase 3: Celery Background Engine & GitHub Two-Way Synchronization**](file:///docs/phases/phase-3-celery-github-sync.md)
   - Celery workers, webhook ingestion with HMAC SHA-256 validation, automated PR column transitions, Outbox sync, and Celery Beat burndown snapshots.
4. [**Phase 4: Modern Shadcn/React Kanban Board & Real-Time SSE**](file:///docs/phases/phase-4-frontend-board-sse.md)
   - `@dnd-kit` drag-and-drop board, optimistic TanStack Query mutations, Server-Sent Events (SSE) live updates, and sprint burndown chart.
5. [**Phase 5: Testing, Hardening, Docker & FastAPI Cloud Deployment**](file:///docs/phases/phase-5-testing-docker-deployment.md)
   - Pytest test suite, Ruff linting, mypy static type checking, multi-stage Dockerfiles, and FastAPI Cloud deployment guide.

For AI agents and developers working on this codebase, consult [**AGENTS.md**](file:///AGENTS.md) for strict coding standards and behavioral instructions.

---

## 🚀 Quickstart (Development)

### Prerequisites
- [Docker](https://www.docker.com/) & Docker Compose
- [`uv`](https://docs.astral.sh/uv/) (>= 0.4.0)
- Node.js (>= 20)

### Starting the Environment
```bash
# 1. Clone the repository
git clone https://github.com/yourusername/gitsprint.git
cd gitsprint

# 2. Copy environment file
cp .env.example .env

# 3. Start database and cache services
docker compose up -d db redis

# 4. Backend setup with uv
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000

# 5. Start Celery worker in a separate terminal
uv run celery -A app.tasks.celery_app worker --loglevel=info

# 6. Frontend setup
cd ../frontend
npm install
npm run dev
```

---

## 📄 License
MIT License. Open source and community-driven.
