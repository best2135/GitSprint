# Phase 2: Domain Schema, CRUD APIs & Redis Cache-Aside Layer

## 1. Objectives
- Design and implement the core SQLModel relational schema: Workspaces, Projects, Workflow Columns, Epics, Sprints, Issues, Subtasks, and Comments.
- Expose cleanly separated endpoints using FastAPI `APIRouter()` adhering to the `fastapi/full-stack-fastapi-template` design.
- Implement robust offset-based pagination (`offset`, `limit`, `total_count`).
- Build a Redis-powered cache-aside layer for high-read views (Kanban board and sprint views) with explicit mutation-driven cache invalidation.
- Apply `slowapi` rate limiting across public, authenticated, and webhook routes.

---

## 2. SQLModel Entity Hierarchy

```
Workspace (Multi-tenant org)
  └── WorkspaceMember (User <-> Workspace with Roles: Owner, Admin, Member)
  └── Project (Key: e.g. "SPRINT", links to GitHub repo: owner/repo)
        ├── WorkflowColumn (e.g. Backlog, Todo, In Progress, In Review, Done)
        ├── Epic (High-level feature initiatives)
        ├── Sprint / Cycle (Timeboxed iterations with story point totals)
        │     └── SprintSnapshot (Historical burndown data points)
        └── Issue (Tasks/Bugs/Stories)
              ├── IssueSubtask (Checklist items)
              ├── IssueComment (Discussion thread synced with GitHub)
              └── IssueGitHubLink (Linked PRs, branches, and commit SHAs)
```

### 2.1 Core Schema Models (`backend/app/models/`)

#### `Issue` Table Model
```python
from enum import Enum
from datetime import datetime, timezone
import uuid
from sqlmodel import SQLModel, Field, Relationship

class Priority(str, Enum):
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

class IssueBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None)
    priority: Priority = Field(default=Priority.NONE)
    story_points: int | None = Field(default=None, ge=0)
    position: float = Field(default=65535.0)  # Fractional indexing for drag-and-drop
    column_id: uuid.UUID = Field(foreign_key="workflowcolumn.id", index=True)
    sprint_id: uuid.UUID | None = Field(default=None, foreign_key="sprint.id", index=True)
    epic_id: uuid.UUID | None = Field(default=None, foreign_key="epic.id", index=True)
    assignee_id: uuid.UUID | None = Field(default=None, foreign_key="user.id", index=True)

class Issue(IssueBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    identifier: str = Field(index=True, unique=True)  # e.g., "SPRINT-42"
    project_id: uuid.UUID = Field(foreign_key="project.id", index=True)
    reporter_id: uuid.UUID = Field(foreign_key="user.id")
    
    # GitHub Synchronization metadata
    github_issue_number: int | None = Field(default=None, index=True)
    github_issue_id: int | None = Field(default=None, index=True)
    github_html_url: str | None = Field(default=None)
    linked_branch_name: str | None = Field(default=None)
    
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
```

---

## 3. Modular APIRouters

Each domain receives its own dedicated router mounted in `backend/app/api/main.py`:

```python
# backend/app/api/main.py
from fastapi import APIRouter
from app.api.routes import auth, users, workspaces, projects, issues, columns, sprints, webhooks, sse

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(workspaces.router, prefix="/workspaces", tags=["workspaces"])
api_router.include_router(projects.router, prefix="/projects", tags=["projects"])
api_router.include_router(columns.router, prefix="/columns", tags=["columns"])
api_router.include_router(issues.router, prefix="/issues", tags=["issues"])
api_router.include_router(sprints.router, prefix="/sprints", tags=["sprints"])
api_router.include_router(webhooks.router, prefix="/webhooks", tags=["webhooks"])
api_router.include_router(sse.router, prefix="/sse", tags=["realtime"])
```

### Standard Offset Pagination Schema
```python
from typing import Generic, TypeVar
from pydantic import BaseModel

T = TypeVar("T")

class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    offset: int
    limit: int
```

---

## 4. Redis Cache-Aside Implementation

### 4.1 Board State Caching
Fetching an entire Kanban board requires joining columns, ordered issues, assignees, and labels. We cache the serialized response in Redis with a 1-hour TTL, busting the cache on any state mutation:

```python
# app/core/redis.py
import json
from redis.asyncio import Redis

BOARD_CACHE_KEY = "gitsprint:cache:board:{project_id}"

async def get_cached_board(redis: Redis, project_id: str) -> dict | None:
    cached = await redis.get(BOARD_CACHE_KEY.format(project_id=project_id))
    return json.loads(cached) if cached else None

async def set_cached_board(redis: Redis, project_id: str, data: dict, ttl: int = 3600) -> None:
    await redis.set(BOARD_CACHE_KEY.format(project_id=project_id), json.dumps(data), ex=ttl)

async def invalidate_board_cache(redis: Redis, project_id: str) -> None:
    await redis.delete(BOARD_CACHE_KEY.format(project_id=project_id))
```

---

## 5. Slowapi Rate Limiting Architecture

```python
# app/core/rate_limit.py
from slowapi import Limiter
from slowapi.util import get_remote_address
from fastapi import Request
from app.core.config import settings

def rate_limit_key(request: Request) -> str:
    # Prefer authenticated user ID, fall back to remote IP
    if hasattr(request.state, "user_id") and request.state.user_id:
        return f"user:{request.state.user_id}"
    return get_remote_address(request)

limiter = Limiter(key_func=rate_limit_key, storage_uri=settings.REDIS_URL)
```

Rate limits applied:
- `/auth/login/*`: `@limiter.limit("5/minute")`
- `/webhooks/github`: `@limiter.limit("300/minute")`
- `/issues/*`, `/projects/*`: `@limiter.limit("120/minute")`

---

## 6. Phase 2 Verification Checklist
- [ ] Alembic migration generated and applied cleanly for all new relational tables.
- [ ] CRUD unit & API tests written in `backend/app/tests/api/` for workspaces, projects, columns, and issues.
- [ ] Kanban Board endpoint (`GET /api/v1/projects/{id}/board`) returns within <15ms on second request (verified cache hit in Redis).
- [ ] Updating an issue's column invalidates `gitsprint:cache:board:{project_id}` immediately.
- [ ] Exceeding rate limit on `/auth/login/access-token` returns HTTP 429 Too Many Requests.
