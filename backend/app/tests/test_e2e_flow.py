import hashlib
import hmac
import json
import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.config import settings
from app.models.issue import Issue
from app.tasks.webhook_worker import process_github_webhook


def test_complete_end_to_end_workflow(client: TestClient, session: Session) -> None:
    # 1. User Registration & Login
    unique_email = f"developer-{uuid.uuid4().hex[:6]}@gitsprint.io"
    password = "StrongPassword123!"

    reg_res = client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": unique_email, "password": password, "full_name": "Dev Flow"},
    )
    assert reg_res.status_code == 201

    login_res = client.post(
        f"{settings.API_V1_STR}/auth/login/access-token",
        data={"username": unique_email, "password": password},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Create Workspace
    ws_slug = f"ws-{uuid.uuid4().hex[:8]}"
    ws_res = client.post(
        f"{settings.API_V1_STR}/workspaces/",
        headers=headers,
        json={"name": "E2E Workspace", "slug": ws_slug},
    )
    assert ws_res.status_code == 201
    workspace_id = ws_res.json()["id"]

    # 3. Create Project with GitHub Repo
    proj_res = client.post(
        f"{settings.API_V1_STR}/projects/",
        headers=headers,
        json={
            "name": "E2E Platform",
            "key": "FLOW",
            "workspace_id": workspace_id,
            "repo_owner": "best2135",
            "repo_name": "GitSprint",
        },
    )
    assert proj_res.status_code == 201
    project = proj_res.json()
    project_id = project["id"]
    assert project["key"] == "FLOW"

    # 4. Verify Kanban Columns Seeded
    cols_res = client.get(
        f"{settings.API_V1_STR}/columns/?project_id={project_id}",
        headers=headers,
    )
    assert cols_res.status_code == 200
    columns = cols_res.json()["data"]
    assert len(columns) == 5

    todo_col = next(c for c in columns if c["name"] == "Todo")
    in_prog_col = next(c for c in columns if c["name"] == "In Progress")
    review_col = next(c for c in columns if c["name"] == "In Review")
    done_col = next(c for c in columns if c["name"] == "Done")

    # 5. Create Issue Card in Todo
    issue_res = client.post(
        f"{settings.API_V1_STR}/issues/",
        headers=headers,
        json={
            "title": "Implement Webhook & SSE Pipeline",
            "project_id": project_id,
            "column_id": todo_col["id"],
            "priority": "high",
            "story_points": 5,
        },
    )
    assert issue_res.status_code == 201
    issue = issue_res.json()
    assert issue["identifier"] == "FLOW-1"
    issue_id = issue["id"]

    # 6. Manual Card Move (Drag-and-drop to In Progress)
    move_res = client.patch(
        f"{settings.API_V1_STR}/issues/{issue_id}/move",
        headers=headers,
        json={"column_id": in_prog_col["id"], "position": 32768.0},
    )
    assert move_res.status_code == 200
    assert move_res.json()["column_id"] == in_prog_col["id"]

    # 7. Automated GitHub PR Open Webhook -> Transitions to In Review
    pr_opened_payload = {
        "action": "opened",
        "repository": {
            "name": "GitSprint",
            "owner": {"login": "best2135"},
            "full_name": "best2135/GitSprint",
        },
        "pull_request": {
            "number": 101,
            "title": "feat: connect pipeline [FLOW-1]",
            "head": {"ref": "feat/FLOW-1-connect"},
            "merged": False,
        },
    }
    raw_payload_open = json.dumps(pr_opened_payload)
    sig_open = (
        "sha256="
        + hmac.new(
            settings.GITHUB_WEBHOOK_SECRET.encode(),
            raw_payload_open.encode(),
            hashlib.sha256,
        ).hexdigest()
    )

    with (
        patch("app.tasks.webhook_worker.engine", session.bind),
        patch("app.tasks.webhook_worker.process_github_webhook.delay") as mock_celery,
    ):
        # Dispatch webhook HTTP call
        hook_res = client.post(
            f"{settings.API_V1_STR}/webhooks/github",
            content=raw_payload_open,
            headers={
                "X-Hub-Signature-256": sig_open,
                "X-GitHub-Event": "pull_request",
                "Content-Type": "application/json",
            },
        )
        assert hook_res.status_code == 202
        assert mock_celery.called

        # Directly run worker task with DB session binding
        worker_res = process_github_webhook(
            event_type="pull_request",
            payload=pr_opened_payload,
        )
        assert worker_res["status"] == "processed"
        assert worker_res["affected_issues"] == 1

    issue_obj = session.get(Issue, uuid.UUID(issue_id))
    assert issue_obj is not None
    session.refresh(issue_obj)
    assert str(issue_obj.column_id) == review_col["id"]

    # 8. Automated GitHub PR Merge Webhook -> Transitions to Done
    pr_merged_payload = {
        "action": "closed",
        "repository": {
            "name": "GitSprint",
            "owner": {"login": "best2135"},
            "full_name": "best2135/GitSprint",
        },
        "pull_request": {
            "number": 101,
            "title": "feat: connect pipeline [FLOW-1]",
            "head": {"ref": "feat/FLOW-1-connect"},
            "merged": True,
        },
    }
    with patch("app.tasks.webhook_worker.engine", session.bind):
        merge_worker_res = process_github_webhook(
            event_type="pull_request",
            payload=pr_merged_payload,
        )
        assert merge_worker_res["status"] == "processed"
        assert merge_worker_res["affected_issues"] == 1

    session.refresh(issue_obj)
    assert str(issue_obj.column_id) == done_col["id"]

    # 9. Verify Final Board State
    board_res = client.get(
        f"{settings.API_V1_STR}/projects/{project_id}/board",
        headers=headers,
    )
    assert board_res.status_code == 200
    board = board_res.json()

    done_column_issues = next(
        c["issues"] for c in board["columns"] if c["column"]["id"] == done_col["id"]
    )
    assert any(i["id"] == issue_id for i in done_column_issues)
