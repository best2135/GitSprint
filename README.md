# 🚀 GitSprint

> **Developer-First Project Management Synced with GitHub.**  
> An open-source, high-velocity Kanban board and sprint tracker that turns GitHub issues and pull requests into an automated, Linear-like developer workflow.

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
- **Cycles & Sprint Burndown**: Plan sprints with story points and track remaining vs. ideal progress with automated Celery Beat snapshot analytics and burndown visualizations.
- **Fluid Drag-and-Drop**: Built on `@dnd-kit` with optimistic UI updates for zero-latency card reordering.
- **Live Multi-User Updates**: Real-time board state updates streamed via Server-Sent Events (SSE).
- **High-Performance Caching**: Redis-backed cache-aside layer for instant board loading with targeted invalidation on mutations.
- **Developer Security**: Encrypted GitHub OAuth credentials at rest and cryptographic HMAC SHA-256 signature verification on webhooks.

---

## 🛠️ Tech Stack

- **Backend**: FastAPI, SQLModel, Alembic, PostgreSQL 16
- **Task Queue & Caching**: Celery, Redis 7
- **Frontend**: React, TypeScript, Vite, Tailwind CSS, shadcn/ui, `@dnd-kit`, TanStack Query
- **Tooling**: `uv` package manager, Ruff, mypy

---

## 🗺️ Project Roadmap

Detailed architecture and milestone plans:

1. [**Phase 1: Foundation, Infrastructure & Core Authentication**](file:///docs/phases/phase-1-foundation-auth.md)
2. [**Phase 2: Domain Schema, CRUD APIs & Redis Cache-Aside Layer**](file:///docs/phases/phase-2-domain-models-cache.md)
3. [**Phase 3: Celery Background Engine & GitHub Two-Way Synchronization**](file:///docs/phases/phase-3-celery-github-sync.md)
4. [**Phase 4: Modern Shadcn/React Kanban Board & Real-Time SSE**](file:///docs/phases/phase-4-frontend-board-sse.md)
5. [**Phase 5: Testing, Hardening, Docker & FastAPI Cloud Deployment**](file:///docs/phases/phase-5-testing-docker-deployment.md)

For coding conventions and agent rules, see [**AGENTS.md**](file:///AGENTS.md).

---

## 🚀 Quickstart

### Prerequisites
- Docker & Docker Compose
- [`uv`](https://docs.astral.sh/uv/)
- Node.js (>= 20)

### 1. Start Database & Cache
```bash
docker compose up -d db redis
```

### 2. Run Backend
```bash
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000
```

### 3. Run Celery Worker (in a separate terminal)
```bash
cd backend
uv run celery -A app.tasks.celery_app worker --loglevel=info
```

### 4. Run Frontend
```bash
cd ../frontend
npm install
npm run dev
```

---

## 📄 License
MIT License. Open source and community-driven.
