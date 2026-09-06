# AGENTS.md — GitSprint Engineering Guidelines & Agent Instructions

Welcome to **GitSprint**, an open-source, developer-first project management platform that bridges GitHub repositories, issues, pull requests, and automated sprints into a modern, high-speed Kanban board.

This document serves as the operational guide and behavioral specification for AI coding agents and human developers collaborating on the GitSprint repository. It follows the standard OpenAI AGENTS specification.

---

## 1. System Architecture & Tech Stack

### Core Philosophy
- **Backend**: 100% Python. No other language code may be introduced to the backend.
- **Frontend**: React (Vite) + TypeScript + Tailwind CSS + shadcn/ui + `@dnd-kit`.
- **Primary Database**: PostgreSQL 16 managed with **SQLModel** (SQLAlchemy + Pydantic) and **Alembic**.
- **Asynchronous Task Queue**: **Celery** backed by **Redis 7** as the message broker.
- **High-Speed Cache & Rate Limiting**: **Redis 7** (cache-aside pattern) and **Slowapi** rate limiting.
- **Package Management**: **`uv`** exclusively for Python dependencies. Do NOT use standard `pip` commands.
- **Formatting & Linting**: **Ruff** for Python, **Prettier** with Tailwind plugin for frontend.
- **Type Safety**: Strict **mypy** for Python (0 errors allowed) and strict **TypeScript** for frontend.

---

## 2. Directory Structure Conventions

The repository mirrors [`fastapi/full-stack-fastapi-template`](https://github.com/fastapi/full-stack-fastapi-template.git) with clean separation:

```
gitsprint/
├── docs/
│   └── phases/                  # Milestone specifications and implementation roadmaps
├── backend/
│   ├── app/
│   │   ├── alembic/             # Database migration versions and env.py
│   │   ├── api/
│   │   │   ├── routes/          # Clean APIRouter instances (auth, workspaces, issues, etc.)
│   │   │   ├── deps.py          # Annotated dependency injections
│   │   │   └── main.py          # Master APIRouter collector
│   │   ├── core/
│   │   │   ├── config.py        # Pydantic v2 Settings from environment
│   │   │   ├── db.py            # Engine, session generators, initial data
│   │   │   ├── security.py      # JWT encoding/decoding, password hashing, Fernet encryption
│   │   │   ├── redis.py         # Async Redis client connection & caching helpers
│   │   │   └── rate_limit.py    # Slowapi Limiter instance & key builders
│   │   ├── models/              # SQLModel table definitions and Pydantic schemas
│   │   ├── tasks/               # Celery worker application & background job definitions
│   │   ├── tests/               # Pytest suite (unit, API integration, worker mocks)
│   │   └── main.py              # FastAPI app instantiation, CORS, lifespan, SSE broadcaster
│   ├── Dockerfile
│   ├── pyproject.toml           # uv project definition, Ruff, mypy, pytest configs
│   └── alembic.ini
├── frontend/
│   ├── src/
│   │   ├── components/          # shadcn/ui primitives, Kanban board, sprint burndown
│   │   ├── hooks/               # useSSE, useBoard, useAuth
│   │   ├── lib/                 # API client, TanStack Query client, utilities
│   │   ├── routes/              # Page layouts and views
│   │   └── types/               # Generated and custom TypeScript definitions
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml           # Postgres, Redis, Celery Worker, Celery Beat, Backend, Frontend
├── AGENTS.md                    # This document
└── README.md
```

---

## 3. Python Coding Standards & Conventions

### 3.1 Package Management
- **Always** use `uv` for package management:
  - Add a package: `uv add <package>`
  - Add a dev package: `uv add --dev <package>`
  - Run commands in virtual environment: `uv run <command>`
  - Lock dependencies: `uv lock`
  - Sync environment: `uv sync`
- **Never** execute bare `pip install` or modify virtualenv packages directly.

### 3.2 Dependency Injection with `Annotated`
All FastAPI dependency injection must use `typing.Annotated` aliases. Define dependencies in `backend/app/api/deps.py`:

```python
from typing import Annotated
from fastapi import Depends
from sqlmodel import Session
from redis.asyncio import Redis
from app.core.db import get_db
from app.core.redis import get_redis
from app.models.user import User
from app.core.security import get_current_user, get_current_active_superuser

# Standard dependency type aliases
SessionDep = Annotated[Session, Depends(get_db)]
RedisDep = Annotated[Redis, Depends(get_redis)]
CurrentUserDep = Annotated[User, Depends(get_current_user)]
CurrentSuperuserDep = Annotated[User, Depends(get_current_active_superuser)]
```

### 3.3 Async vs. Sync Guidelines
- Route handlers that perform I/O against Redis, Server-Sent Events (SSE), or external HTTP clients (`httpx`) must be defined with `async def`.
- Database operations using SQLModel with standard relational sessions should be clean and synchronous within session contexts, or using SQLModel async sessions where specified.
- Never perform blocking network requests (e.g., calling GitHub REST API directly) inside a request handler; offload them to Celery.

### 3.4 Data Models & SQLModel
- Separate pure database tables from API input/output schemas using SQLModel's layered inheritance:
  - `<Entity>Base`: Common fields (Pydantic validation).
  - `<Entity>`: Database table model (`table=True`), primary keys, foreign keys, relationships.
  - `<Entity>Create`: Schema for incoming creation payloads.
  - `<Entity>Update`: Schema with optional fields for PATCH operations.
  - `<Entity>Public`: Schema for outbound API serialization (excluding sensitive attributes).
  - `<Entity>sPublic`: Container schema for paginated responses (`data: list[<Entity>Public]`, `count: int`).
- Use UUIDv4 or auto-incrementing integer IDs consistently across entities.
- Store timestamps in UTC using `datetime.now(timezone.utc)`.

### 3.5 Database Migrations
- Track all database schema evolutions using Alembic.
- Auto-generate migrations:
  ```bash
  uv run alembic revision --autogenerate -m "describe changes"
  ```
- Apply migrations:
  ```bash
  uv run alembic upgrade head
  ```
- Verify migration script contents before committing.

### 3.6 Celery Background Tasks
- Celery tasks reside under `backend/app/tasks/`.
- Tasks must be idempotent. External network calls (GitHub API) can fail and be retried.
- Use explicit retries with exponential backoff:
  ```python
  @celery_app.task(bind=True, max_retries=5, default_retry_delay=10)
  def sync_issue_to_github(self, issue_id: str):
      try:
          ...
      except TransientGitHubError as exc:
          raise self.retry(exc=exc, countdown=2 ** self.request.retries)
  ```
- Serialize task arguments using JSON-compatible types (pass UUIDs or IDs, not ORM session objects).

### 3.7 Redis Caching & Invalidation
- High-read endpoints (e.g., `GET /api/v1/projects/{id}/board`) implement the cache-aside pattern.
- Redis key naming convention:
  `gitsprint:cache:workspace:{workspace_id}:board:{project_id}`
  `gitsprint:cache:sprint:{sprint_id}:burndown`
- Invalidate cache keys via targeted deletion whenever an issue is created, moved, or updated.

### 3.8 Rate Limiting with `slowapi`
- Public authentication routes: Limit to `5/minute` per client IP.
- Webhook receiver: Rate limit generously (`300/minute`) and validate HMAC signature before any database lookup.
- Authenticated user endpoints: Default to `120/minute` per user ID.

---

## 4. Frontend Standards

- **Component Library**: Use shadcn/ui components (located in `frontend/src/components/ui/`).
- **Drag & Drop**: Use `@dnd-kit/core`, `@dnd-kit/sortable` for the Kanban board.
- **Server State**: TanStack Query (`@tanstack/react-query`) with explicit query keys.
- **Optimistic Updates**: When a card is dragged to a new column, update local UI state immediately, then commit via API mutation, rolling back on error.
- **Real-Time Updates**: Listen to Server-Sent Events (`/api/v1/sse/subscribe?project_id=...`) to trigger query invalidations across connected clients.

---

## 5. Development & Testing Commands

```bash
# Backend Setup & Tooling
cd backend
uv sync
uv run ruff check app tests
uv run ruff format app tests
uv run mypy app
uv run pytest app/tests -v

# Run Alembic Migrations
uv run alembic upgrade head

# Run Local Development Servers
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
uv run celery -A app.tasks.celery_app worker --loglevel=info
uv run celery -A app.tasks.celery_app beat --loglevel=info

# Frontend Development
cd ../frontend
npm install
npm run dev
npm run lint
npm run build
```

---

## 6. Security & Guardrails

- **No Plaintext Tokens**: GitHub OAuth access tokens must be encrypted before database storage using Fernet symmetric encryption (`app.core.security.encrypt_token`).
- **GitHub Webhook Verification**: Every payload delivered to `/api/v1/webhooks/github` must strictly verify `X-Hub-Signature-256` against `WEBHOOK_SECRET` using constant-time comparison (`hmac.compare_digest`).
- **Input Validation**: Never execute raw or concatenated SQL. Use SQLModel/SQLAlchemy parameterized queries.
- **CORS Configuration**: Restrict CORS origins in production using environment variables.
- **Conventional Commits**: Format commit messages following standard conventions:
  - `feat: add automated column move on PR merge`
  - `fix: correct burndown ideal trendline calculation`
  - `docs: update phase 2 model specifications`
  - `test: add slowapi rate limiting tests`
