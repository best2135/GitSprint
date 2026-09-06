# Phase 1: Foundation, Infrastructure & Core Authentication

## 1. Objectives
- Establish the containerized development environment using Docker Compose (PostgreSQL 16, Redis 7, Backend, Frontend).
- Initialize the Python backend package structure using `uv` with `pyproject.toml`, Ruff, mypy, and pytest.
- Configure SQLModel engine, database session dependencies, and Alembic database migration pipeline.
- Implement user authentication with JWT access/refresh tokens and GitHub OAuth integration with Fernet token encryption at rest.
- Provide `Annotated` dependency injection shortcuts (`SessionDep`, `CurrentUserDep`, `CurrentSuperuserDep`).

---

## 2. Infrastructure Specification (`docker-compose.yml`)

Services required:
- **`db`**: `postgres:16-alpine`
  - Ports: `5432:5432`
  - Volumes: `postgres_data:/var/lib/postgresql/data`
  - Health check: `pg_isready -U ${POSTGRES_USER}`
- **`redis`**: `redis:7-alpine`
  - Ports: `6379:6379`
  - Volumes: `redis_data:/data`
  - Command: `redis-server --appendonly yes`
- **`backend`**:
  - Build context: `./backend`
  - Environment: `.env`
  - Depends on: `db` (condition: service_healthy), `redis` (condition: service_started)
  - Volumes: `./backend:/app` (live reload during development)
  - Ports: `8000:8000`
- **`celery_worker`**:
  - Build context: `./backend`
  - Command: `celery -A app.tasks.celery_app worker --loglevel=info`
  - Depends on: `backend`, `redis`, `db`
- **`celery_beat`**:
  - Build context: `./backend`
  - Command: `celery -A app.tasks.celery_app beat --loglevel=info`
  - Depends on: `backend`, `redis`, `db`
- **`frontend`**:
  - Build context: `./frontend`
  - Ports: `5173:5173`
  - Volumes: `./frontend:/app`

---

## 3. Backend Package & Tooling Setup (`uv`)

Initialize backend with `uv` in `backend/pyproject.toml`:
```toml
[project]
name = "gitsprint-backend"
version = "0.1.0"
description = "GitSprint Backend - GitHub-Native Jira & Linear Alternative"
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.30.0",
    "sqlmodel>=0.0.22",
    "alembic>=1.13.0",
    "psycopg[binary]>=3.2.0",
    "pydantic>=2.8.0",
    "pydantic-settings>=2.4.0",
    "pyjwt[crypto]>=2.9.0",
    "pwdlib[argon2]>=0.2.0",
    "cryptography>=43.0.0",
    "redis>=5.0.8",
    "slowapi>=0.1.9",
    "celery>=5.4.0",
    "httpx>=0.27.0",
    "sse-starlette>=2.1.3",
]

[dependency-groups]
dev = [
    "pytest>=8.3.0",
    "pytest-asyncio>=0.24.0",
    "mypy>=1.11.0",
    "ruff>=0.6.0",
    "types-redis>=4.6.0",
]

[tool.ruff]
line-length = 88
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]

[tool.mypy]
strict = true
plugins = ["pydantic.mypy"]
```

---

## 4. Core Security & Authentication Flow

### 4.1 Token Encryption for Third-Party Tokens
GitHub OAuth access tokens must never be stored in plaintext. We utilize Fernet symmetric encryption with a dedicated secret key:
```python
# app/core/security.py
from cryptography.fernet import Fernet
from app.core.config import settings

def get_fernet() -> Fernet:
    return Fernet(settings.FERNET_KEY.encode())

def encrypt_token(plain_token: str) -> str:
    return get_fernet().encrypt(plain_token.encode()).decode()

def decrypt_token(encrypted_token: str) -> str:
    return get_fernet().decrypt(encrypted_token.encode()).decode()
```

### 4.2 GitHub OAuth Flow
1. **Initiation**: `GET /api/v1/auth/github/authorize` -> Generates cryptographically secure `state` parameter, stores in Redis with 10-minute TTL, redirects user to `https://github.com/login/oauth/authorize?client_id=...&scope=repo,read:user,user:email&state=...`.
2. **Callback**: `GET /api/v1/auth/github/callback?code=...&state=...`:
   - Validates state against Redis.
   - Exchanges code for GitHub Access Token via GitHub API (`https://github.com/login/oauth/access_token`).
   - Fetches user profile (`https://api.github.com/user`) and primary email (`https://api.github.com/user/emails`).
   - Upserts `User` record in PostgreSQL.
   - Encrypts GitHub token via `encrypt_token()` and stores in `user.github_access_token_encrypted`.
   - Generates GitSprint JWT Access and Refresh Tokens.
   - Redirects to frontend with tokens or sets secure HTTP-only cookies.

### 4.3 Annotated Dependency Injection (`app/api/deps.py`)
```python
from typing import Annotated
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session
from app.core.db import get_db
from app.core.security import decode_jwt_token
from app.models.user import User

reusable_oauth2 = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login/access-token")

SessionDep = Annotated[Session, Depends(get_db)]
TokenDep = Annotated[str, Depends(reusable_oauth2)]

def get_current_user(session: SessionDep, token: TokenDep) -> User:
    user_id = decode_jwt_token(token)
    user = session.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Inactive or non-existent user"
        )
    return user

CurrentUserDep = Annotated[User, Depends(get_current_user)]
```

---

## 5. Alembic Database Migration Setup
- Configure `backend/app/alembic/env.py` to import `SQLModel.metadata`.
- Generate baseline migration:
  ```bash
  uv run alembic revision --autogenerate -m "Initial baseline with users and oauth accounts"
  uv run alembic upgrade head
  ```

---

## 6. Phase 1 Verification Checklist
- [ ] `docker compose up -d db redis` passes healthchecks.
- [ ] `uv run ruff check .` passes without errors.
- [ ] `uv run mypy app` passes strict type validation.
- [ ] `uv run pytest app/tests/api/test_auth.py` validates registration, JWT issuance, token refresh, and invalid token rejection.
- [ ] Mocked GitHub OAuth flow completes successfully and persists encrypted token.
