from fastapi.testclient import TestClient

from app.core.config import settings


def test_full_domain_lifecycle(
    client: TestClient, user_token_headers: dict[str, str]
) -> None:
    # 1. Create Workspace
    ws_res = client.post(
        f"{settings.API_V1_STR}/workspaces/",
        headers=user_token_headers,
        json={"name": "Engineering Team", "slug": "engineering"},
    )
    assert ws_res.status_code == 201
    workspace = ws_res.json()
    assert workspace["slug"] == "engineering"
    workspace_id = workspace["id"]

    # 2. List Workspaces
    ws_list_res = client.get(
        f"{settings.API_V1_STR}/workspaces/",
        headers=user_token_headers,
    )
    assert ws_list_res.status_code == 200
    assert ws_list_res.json()["count"] >= 1

    # 3. Create Project in Workspace
    proj_res = client.post(
        f"{settings.API_V1_STR}/projects/",
        headers=user_token_headers,
        json={
            "name": "GitSprint Web",
            "key": "SPRINT",
            "workspace_id": workspace_id,
            "repo_owner": "best2135",
            "repo_name": "GitSprint",
        },
    )
    assert proj_res.status_code == 201
    project = proj_res.json()
    assert project["key"] == "SPRINT"
    project_id = project["id"]

    # 4. Verify Default Workflow Columns Were Seeded
    cols_res = client.get(
        f"{settings.API_V1_STR}/columns/?project_id={project_id}",
        headers=user_token_headers,
    )
    assert cols_res.status_code == 200
    columns = cols_res.json()["data"]
    assert len(columns) == 5
    col_names = [c["name"] for c in columns]
    assert "Backlog" in col_names
    assert "Todo" in col_names
    assert "In Progress" in col_names
    assert "In Review" in col_names
    assert "Done" in col_names

    todo_col = next(c for c in columns if c["name"] == "Todo")
    done_col = next(c for c in columns if c["name"] == "Done")

    # 5. Create a Sprint
    sprint_res = client.post(
        f"{settings.API_V1_STR}/sprints/",
        headers=user_token_headers,
        json={
            "name": "Sprint 1",
            "goal": "Build Phase 2 domain models",
            "project_id": project_id,
        },
    )
    assert sprint_res.status_code == 201
    sprint = sprint_res.json()
    assert sprint["status"] == "planning"
    sprint_id = sprint["id"]

    # Activate Sprint
    sprint_act_res = client.patch(
        f"{settings.API_V1_STR}/sprints/{sprint_id}",
        headers=user_token_headers,
        json={"status": "active"},
    )
    assert sprint_act_res.status_code == 200
    assert sprint_act_res.json()["status"] == "active"

    # 6. Create an Epic
    epic_res = client.post(
        f"{settings.API_V1_STR}/epics/",
        headers=user_token_headers,
        json={
            "name": "Core Platform",
            "project_id": project_id,
            "color": "#6366f1",
        },
    )
    assert epic_res.status_code == 201
    epic = epic_res.json()
    epic_id = epic["id"]

    # 7. Create Issues with Auto-Identifiers
    issue1_res = client.post(
        f"{settings.API_V1_STR}/issues/",
        headers=user_token_headers,
        json={
            "title": "Build workspace and project APIs",
            "project_id": project_id,
            "column_id": todo_col["id"],
            "sprint_id": sprint_id,
            "epic_id": epic_id,
            "story_points": 5,
            "priority": "high",
        },
    )
    assert issue1_res.status_code == 201
    issue1 = issue1_res.json()
    assert issue1["identifier"] == "SPRINT-1"
    assert issue1["story_points"] == 5

    issue2_res = client.post(
        f"{settings.API_V1_STR}/issues/",
        headers=user_token_headers,
        json={
            "title": "Set up Redis board caching",
            "project_id": project_id,
            "column_id": todo_col["id"],
            "sprint_id": sprint_id,
            "story_points": 3,
            "priority": "medium",
        },
    )
    assert issue2_res.status_code == 201
    issue2 = issue2_res.json()
    assert issue2["identifier"] == "SPRINT-2"

    # 8. Add Subtask and Comment
    subtask_res = client.post(
        f"{settings.API_V1_STR}/issues/{issue1['id']}/subtasks",
        headers=user_token_headers,
        json={"title": "Write SQLModel migrations", "issue_id": issue1["id"]},
    )
    assert subtask_res.status_code == 201
    assert subtask_res.json()["title"] == "Write SQLModel migrations"

    comment_res = client.post(
        f"{settings.API_V1_STR}/issues/{issue1['id']}/comments",
        headers=user_token_headers,
        json={"content": "Ready for initial testing", "issue_id": issue1["id"]},
    )
    assert comment_res.status_code == 201
    assert comment_res.json()["content"] == "Ready for initial testing"

    # 9. Get Board (Cache-Aside: first call computes, second call hits Redis)
    board1_res = client.get(
        f"{settings.API_V1_STR}/projects/{project_id}/board",
        headers=user_token_headers,
    )
    assert board1_res.status_code == 200
    board1 = board1_res.json()
    assert board1["project"]["id"] == project_id
    assert len(board1["columns"]) == 5
    assert board1["active_sprint"]["id"] == sprint_id

    # Second board call (cached)
    board2_res = client.get(
        f"{settings.API_V1_STR}/projects/{project_id}/board",
        headers=user_token_headers,
    )
    assert board2_res.status_code == 200
    assert board2_res.json() == board1

    # 10. Drag-and-Drop Card Move (moves issue from Todo to Done with fractional index)
    move_res = client.patch(
        f"{settings.API_V1_STR}/issues/{issue1['id']}/move",
        headers=user_token_headers,
        json={"column_id": done_col["id"], "position": 2500.0},
    )
    assert move_res.status_code == 200
    moved_issue = move_res.json()
    assert moved_issue["column_id"] == done_col["id"]
    assert moved_issue["position"] == 2500.0

    # 11. Verify Cache Invalidation: next board call reflects the moved card
    board3_res = client.get(
        f"{settings.API_V1_STR}/projects/{project_id}/board",
        headers=user_token_headers,
    )
    assert board3_res.status_code == 200
    board3 = board3_res.json()
    done_column_issues = next(
        c["issues"] for c in board3["columns"] if c["column"]["name"] == "Done"
    )
    assert any(i["id"] == issue1["id"] for i in done_column_issues)
