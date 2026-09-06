import uuid

from fastapi.testclient import TestClient

from app.core.config import settings


def test_issue_operations_and_subtasks(
    client: TestClient, user_token_headers: dict[str, str]
) -> None:
    # 1. Setup workspace & project
    slug = f"ws-{uuid.uuid4().hex[:8]}"
    ws_res = client.post(
        f"{settings.API_V1_STR}/workspaces/",
        headers=user_token_headers,
        json={"name": "Issue Test Workspace", "slug": slug},
    )
    ws_id = ws_res.json()["id"]

    proj_res = client.post(
        f"{settings.API_V1_STR}/projects/",
        headers=user_token_headers,
        json={"name": "Issue Project", "key": "ISSUE", "workspace_id": ws_id},
    )
    proj_id = proj_res.json()["id"]

    # 2. Get seeded columns
    cols_res = client.get(
        f"{settings.API_V1_STR}/columns/?project_id={proj_id}",
        headers=user_token_headers,
    )
    columns = cols_res.json()["data"]
    todo_col = next(c for c in columns if c["name"] == "Todo")
    done_col = next(c for c in columns if c["name"] == "Done")

    # 3. Create issue
    issue_res = client.post(
        f"{settings.API_V1_STR}/issues/",
        headers=user_token_headers,
        json={
            "title": "Initial Issue",
            "description": "Details about issue",
            "project_id": proj_id,
            "column_id": todo_col["id"],
            "priority": "urgent",
            "story_points": 8,
        },
    )
    assert issue_res.status_code == 201
    issue = issue_res.json()
    assert issue["identifier"] == "ISSUE-1"
    assert issue["priority"] == "urgent"
    assert issue["story_points"] == 8
    issue_id = issue["id"]

    # 4. Patch issue attributes
    patch_res = client.patch(
        f"{settings.API_V1_STR}/issues/{issue_id}",
        headers=user_token_headers,
        json={"priority": "low", "title": "Updated Issue Title"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["priority"] == "low"
    assert patch_res.json()["title"] == "Updated Issue Title"

    # 5. Move issue card
    move_res = client.patch(
        f"{settings.API_V1_STR}/issues/{issue_id}/move",
        headers=user_token_headers,
        json={"column_id": done_col["id"], "position": 1234.5},
    )
    assert move_res.status_code == 200
    assert move_res.json()["column_id"] == done_col["id"]
    assert move_res.json()["position"] == 1234.5

    # 6. Subtask operations
    subtask_res = client.post(
        f"{settings.API_V1_STR}/issues/{issue_id}/subtasks",
        headers=user_token_headers,
        json={"title": "Check database migrations", "issue_id": issue_id},
    )
    assert subtask_res.status_code == 201
    subtask = subtask_res.json()
    assert subtask["completed"] is False
    subtask_id = subtask["id"]

    # Toggle subtask completion
    toggle_res = client.patch(
        f"{settings.API_V1_STR}/issues/subtasks/{subtask_id}",
        headers=user_token_headers,
        json={"completed": True},
    )
    assert toggle_res.status_code == 200
    assert toggle_res.json()["completed"] is True

    # 7. Delete issue
    del_res = client.delete(
        f"{settings.API_V1_STR}/issues/{issue_id}",
        headers=user_token_headers,
    )
    assert del_res.status_code == 200

    # 8. Confirm 404
    get_res = client.get(
        f"{settings.API_V1_STR}/issues/{issue_id}",
        headers=user_token_headers,
    )
    assert get_res.status_code == 404
