# Phase 3: Celery Background Engine & GitHub Two-Way Synchronization

## 1. Objectives
- Configure the Celery task queue application using Redis as the message broker.
- Build a resilient, high-throughput GitHub Webhook ingestion endpoint with cryptographic HMAC SHA-256 validation.
- Implement background webhook processing workers for automated column movements driven by Pull Request and Issue events.
- Implement the Outbox Pattern to synchronize local issue creations and updates back to GitHub Issues via the GitHub REST API.
- Deploy Celery Beat scheduled tasks for periodic sprint burndown data point snapshots.

---

## 2. Celery Worker Architecture (`backend/app/tasks/`)

### 2.1 Celery App Configuration (`celery_app.py`)
```python
from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

celery_app = Celery(
    "gitsprint_tasks",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.tasks.webhook_worker",
        "app.tasks.outbox_worker",
        "app.tasks.burndown_worker",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_routes={
        "app.tasks.webhook_worker.*": {"queue": "webhooks"},
        "app.tasks.outbox_worker.*": {"queue": "outbox"},
        "app.tasks.burndown_worker.*": {"queue": "analytics"},
    },
    beat_schedule={
        "snapshot-active-sprints-hourly": {
            "task": "app.tasks.burndown_worker.snapshot_active_sprints",
            "schedule": crontab(minute=0),  # Every hour on the hour
        },
    },
)
```

---

## 3. GitHub Webhook Ingestion Pipeline

### 3.1 Secure Endpoint Verification (`app/api/routes/webhooks.py`)
Incoming payloads are cryptographically verified in constant time before being pushed to Celery:

```python
import hmac
import hashlib
from fastapi import APIRouter, Request, Header, HTTPException, status
from app.tasks.webhook_worker import process_github_webhook
from app.core.config import settings

router = APIRouter()

def verify_github_signature(payload: bytes, signature_header: str | None, secret: str) -> bool:
    if not signature_header:
        return False
    hash_type, signature = signature_header.split("=")
    if hash_type != "sha256":
        return False
    mac = hmac.new(secret.encode(), msg=payload, digestmod=hashlib.sha256)
    return hmac.compare_digest(mac.hexdigest(), signature)

@router.post("/github", status_code=status.HTTP_202_ACCEPTED)
async def github_webhook_endpoint(
    request: Request,
    x_github_event: str = Header(...),
    x_hub_signature_256: str | None = Header(None),
):
    body = await request.body()
    if not verify_github_signature(body, x_hub_signature_256, settings.GITHUB_WEBHOOK_SECRET):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid signature")
    
    # Immediately offload to Celery worker queue
    process_github_webhook.delay(event_type=x_github_event, payload=await request.json())
    return {"status": "accepted"}
```

---

## 4. Automated Workflow Transitions (`app/tasks/webhook_worker.py`)

### 4.1 Automated PR State Machine
When developers open, review, or merge Pull Requests on GitHub, linked GitSprint cards automatically advance:

```
[Issue in "Todo" or "In Progress"]
             │
             │ PR Opened (links SPRINT-12)
             ▼
      ["In Review"]
             │
             │ PR Review Approved
             ▼
   ["Ready for Merge"]
             │
             │ PR Merged into main/default
             ▼
          ["Done"] ──> (Auto-close issue & update sprint velocity)
```

### 4.2 PR Extraction Logic
The worker parses PR titles, branches, and bodies for issue references:
- Branch pattern: `feature/SPRINT-42-auth-flow` -> matches `SPRINT-42`
- Commit/PR body: `Fixes #42`, `Closes SPRINT-42`, `Resolves #42`

---

## 5. Outbox Pattern: Local to GitHub Sync (`app/tasks/outbox_worker.py`)

When an issue or comment is created in GitSprint, an outbox task communicates with GitHub:
1. `sync_issue_to_github(issue_id)`:
   - Fetches decrypted GitHub token for project owner.
   - Calls `POST https://api.github.com/repos/{owner}/{repo}/issues`.
   - Records returned `github_issue_number` and `github_html_url` on the local `Issue`.
2. `sync_status_to_github(issue_id)`:
   - If issue moved to "Done": Closes corresponding GitHub issue via `PATCH /repos/{owner}/{repo}/issues/{num}` (`state: "closed"`).
   - If moved back to "In Progress": Reopens GitHub issue (`state: "open"`).

---

## 6. Celery Beat Burndown Worker (`app/tasks/burndown_worker.py`)

Every hour, `snapshot_active_sprints` iterates over all sprints with status `active`:
- Sums `story_points` across all issues where column is mapped to `completed` category.
- Sums remaining unfinished story points.
- Inserts a record into `SprintSnapshot(sprint_id, remaining_points, completed_points, snapshot_at)`.
- Updates Redis burndown cache for the frontend chart.

---

## 7. Phase 3 Verification Checklist
- [ ] Celery worker boots and successfully connects to Redis broker.
- [ ] Celery Beat triggers scheduled jobs according to crontab schedule.
- [ ] Webhook endpoint rejects requests with invalid or missing HMAC signatures.
- [ ] Simulated GitHub `pull_request` "opened" webhook moves linked card to "In Review".
- [ ] Simulated GitHub `pull_request` "closed" (with `merged: true`) webhook moves card to "Done" and updates sprint metrics.
- [ ] Outbox worker handles GitHub API rate limits and network retries gracefully using exponential backoff.
