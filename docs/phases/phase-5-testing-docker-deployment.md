# Phase 5: Testing, Hardening, Docker & FastAPI Cloud Deployment

## 1. Objectives
- Establish a rigorous automated test suite using `pytest` covering API endpoints, authentication flows, Celery workers, and webhook HMAC signature checks.
- Enforce static analysis with `mypy` (strict mode, 0 errors) and automated linting/formatting with `Ruff`.
- Author production-ready, multi-stage Dockerfiles for both backend and frontend.
- Provide a deployment guide and configuration for FastAPI Cloud and containerized cloud providers.

---

## 2. Automated Test Suite Architecture (`backend/app/tests/`)

### 2.1 Test Directory Structure
```
backend/app/tests/
├── conftest.py               # Fixtures: test DB engine, clean session, mock redis, test client
├── api/
│   ├── test_auth.py          # Registration, login, JWT issuance, token encryption
│   ├── test_workspaces.py    # Workspace isolation & role-based permissions
│   ├── test_projects.py      # Project creation and repo linking
│   ├── test_issues.py        # Issue CRUD, position reordering, subtasks
│   ├── test_sprints.py       # Sprint lifecycle & burndown snapshot calculation
│   └── test_webhooks.py      # HMAC signature validation & webhook rejection
├── tasks/
│   ├── test_webhook_worker.py # GitHub PR open/merge to column state transitions
│   └── test_outbox_worker.py  # Outbox task dispatch and retry behavior
└── utils/
    ├── mock_github.py        # Fixture payloads for GitHub PR & Issue webhooks
    └── user.py               # User creation utilities
```

### 2.2 Pytest Configuration (`conftest.py`)
```python
import pytest
from collections.abc import Generator
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool
from app.main import app
from app.api.deps import get_db

@pytest.fixture(name="session")
def session_fixture() -> Generator[Session, None, None]:
    # In-memory SQLite engine with StaticPool for instantaneous test execution
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    SQLModel.metadata.drop_all(engine)

@pytest.fixture(name="client")
def client_fixture(session: Session) -> Generator[TestClient, None, None]:
    def get_session_override():
        return session

    app.dependency_overrides[get_db] = get_session_override
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
```

---

## 3. Production Docker Packaging

### 3.1 Backend Multi-Stage Dockerfile (`backend/Dockerfile`)
```dockerfile
# Stage 1: Build virtual environment with uv
FROM python:3.11-slim AS builder

WORKDIR /app
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Stage 2: Runtime image
FROM python:3.11-slim AS runner

WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1

# Create non-root user
RUN addgroup --system appgroup && adduser --system --group appuser

COPY --from=builder /app/.venv /app/.venv
COPY alembic.ini ./
COPY app ./app

USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 3.2 Frontend Multi-Stage Dockerfile (`frontend/Dockerfile`)
```dockerfile
# Stage 1: Build frontend assets
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

# Stage 2: Serve with Nginx
FROM nginx:alpine AS runner
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

---

## 4. FastAPI Cloud & Cloud Deployment Guide

### 4.1 Deployment Checklist
1. **Managed PostgreSQL**: Provision a PostgreSQL 16 instance (e.g. Neon, Supabase, AWS RDS). Note the connection string `postgresql://...`.
2. **Managed Redis**: Provision Redis 7 instance (e.g. Upstash, AWS ElastiCache, Dragonfly). Note the `rediss://...` URL.
3. **Environment Secrets**:
   - `SECRET_KEY`: 256-bit cryptographically secure string (`openssl rand -hex 32`).
   - `FERNET_KEY`: 32-byte url-safe base64 string (`python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`).
   - `GITHUB_CLIENT_ID` & `GITHUB_CLIENT_SECRET`: Configured in GitHub Developer Settings.
   - `GITHUB_WEBHOOK_SECRET`: Configured in GitHub Repository Webhook settings.
4. **Database Migrations on Release**:
   Run `alembic upgrade head` as a release phase command prior to spinning up API workers.
5. **Worker Daemonization**:
   Deploy Celery worker and Celery Beat as separate worker dynos / container instances.

---

## 5. Phase 5 Verification Checklist
- [ ] `uv run pytest app/tests` passes 100% of test cases.
- [ ] `uv run ruff check .` passes cleanly with 0 warnings.
- [ ] `uv run mypy app` completes with 0 type errors.
- [ ] Backend Docker image builds and runs successfully without root permissions.
- [ ] Complete end-to-end integration test passes: user signs in, creates a project, receives simulated GitHub webhook, and card updates via SSE.
