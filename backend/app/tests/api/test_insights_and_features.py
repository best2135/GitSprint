import uuid
from datetime import UTC, datetime
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.config import settings
from app.models.commit import CommitFileChange, GitCommit
from app.tasks.commit_scanner import cluster_commits_into_features


def test_commits_features_and_insights_lifecycle(
    client: TestClient,
    session: Session,
    user_token_headers: dict[str, str],
) -> None:
    # 1. Setup workspace & project
    slug = f"ws-{uuid.uuid4().hex[:8]}"
    ws_res = client.post(
        f"{settings.API_V1_STR}/workspaces/",
        headers=user_token_headers,
        json={"name": "Intelligence Workspace", "slug": slug},
    )
    assert ws_res.status_code == 201
    ws_id = ws_res.json()["id"]

    proj_res = client.post(
        f"{settings.API_V1_STR}/projects/",
        headers=user_token_headers,
        json={
            "name": "Intelligence Project",
            "key": "INTEL",
            "workspace_id": ws_id,
            "repo_owner": "testowner",
            "repo_name": "testrepo",
        },
    )
    assert proj_res.status_code == 201
    proj_id = uuid.UUID(proj_res.json()["id"])

    # 2. Seed commits with conventional commit messages
    c1 = GitCommit(
        sha="abc001",
        message="feat(auth): implement oauth login",
        author_name="Alice Dev",
        author_email="alice@example.com",
        committed_at=datetime.now(UTC),
        additions=120,
        deletions=10,
        total_changes=130,
        files_changed_count=3,
        conventional_type="feat",
        conventional_scope="auth",
        html_url="https://github.com/testowner/testrepo/commit/abc001",
        project_id=proj_id,
    )
    c2 = GitCommit(
        sha="abc002",
        message="fix(auth): handle expired jwt tokens",
        author_name="Alice Dev",
        author_email="alice@example.com",
        committed_at=datetime.now(UTC),
        additions=15,
        deletions=5,
        total_changes=20,
        files_changed_count=1,
        conventional_type="fix",
        conventional_scope="auth",
        html_url="https://github.com/testowner/testrepo/commit/abc002",
        project_id=proj_id,
    )
    c3 = GitCommit(
        sha="abc003",
        message="feat(board): add drag and drop reordering",
        author_name="Bob Builder",
        author_email="bob@example.com",
        committed_at=datetime.now(UTC),
        additions=250,
        deletions=30,
        total_changes=280,
        files_changed_count=4,
        conventional_type="feat",
        conventional_scope="board",
        html_url="https://github.com/testowner/testrepo/commit/abc003",
        project_id=proj_id,
    )
    session.add(c1)
    session.add(c2)
    session.add(c3)
    session.commit()
    session.refresh(c1)
    session.refresh(c2)
    session.refresh(c3)

    # Seed file changes for hotspots
    session.add(
        CommitFileChange(
            filename="src/auth/jwt.py",
            status="modified",
            additions=120,
            deletions=10,
            changes=130,
            commit_id=c1.id,
            project_id=proj_id,
        )
    )
    session.add(
        CommitFileChange(
            filename="src/auth/jwt.py",
            status="modified",
            additions=15,
            deletions=5,
            changes=20,
            commit_id=c2.id,
            project_id=proj_id,
        )
    )
    session.add(
        CommitFileChange(
            filename="src/components/Board.tsx",
            status="added",
            additions=250,
            deletions=30,
            changes=280,
            commit_id=c3.id,
            project_id=proj_id,
        )
    )
    session.commit()

    # 3. Test Feature clustering
    features = cluster_commits_into_features(session, proj_id)
    assert len(features) >= 2

    # 4. Test GET /projects/{id}/commits
    commits_res = client.get(
        f"{settings.API_V1_STR}/projects/{proj_id}/commits",
        headers=user_token_headers,
    )
    assert commits_res.status_code == 200
    data = commits_res.json()
    assert data["count"] == 3
    assert len(data["data"]) == 3

    # Filter by category
    feat_res = client.get(
        f"{settings.API_V1_STR}/projects/{proj_id}/commits?category=feat",
        headers=user_token_headers,
    )
    assert feat_res.status_code == 200
    assert feat_res.json()["count"] == 2

    # Search commits
    search_res = client.get(
        f"{settings.API_V1_STR}/projects/{proj_id}/commits?search=jwt",
        headers=user_token_headers,
    )
    assert search_res.status_code == 200
    assert search_res.json()["count"] == 1
    assert "jwt" in search_res.json()["data"][0]["message"].lower()

    # 5. Test GET /projects/{id}/features
    features_res = client.get(
        f"{settings.API_V1_STR}/projects/{proj_id}/features",
        headers=user_token_headers,
    )
    assert features_res.status_code == 200
    f_data = features_res.json()
    assert f_data["count"] >= 2
    auth_feat = next(
        f for f in f_data["data"] if f["scope"] == "auth" or "Auth" in f["title"]
    )
    assert auth_feat["total_commits"] >= 1
    assert len(auth_feat["commits"]) >= 1

    # Single feature detail
    feat_detail_res = client.get(
        f"{settings.API_V1_STR}/projects/{proj_id}/features/{auth_feat['id']}",
        headers=user_token_headers,
    )
    assert feat_detail_res.status_code == 200
    assert feat_detail_res.json()["id"] == auth_feat["id"]

    # 6. Test GET /projects/{id}/insights
    insights_res = client.get(
        f"{settings.API_V1_STR}/projects/{proj_id}/insights",
        headers=user_token_headers,
    )
    assert insights_res.status_code == 200
    insights = insights_res.json()
    assert insights["total_commits"] == 3
    assert insights["total_additions"] == 385
    assert insights["total_deletions"] == 45
    assert insights["active_contributors_count"] == 2

    # Verify hotspots
    hotspots = insights["hotspots"]
    assert len(hotspots) >= 2
    top_file = hotspots[0]
    assert top_file["filename"] == "src/auth/jwt.py"
    assert top_file["changes_count"] == 2

    # Verify contributors leaderboard
    contributors = insights["contributors"]
    assert len(contributors) == 2
    assert contributors[0]["name"] == "Alice Dev"
    assert contributors[0]["commits_count"] == 2

    # 7. Test POST /projects/{id}/commits/sync
    with patch(
        "app.tasks.commit_scanner.scan_project_commits.delay"
    ) as mock_scan:
        mock_scan.return_value.id = "fake-task-123"
        sync_res = client.post(
            f"{settings.API_V1_STR}/projects/{proj_id}/commits/sync",
            headers=user_token_headers,
        )
        assert sync_res.status_code == 202
        assert sync_res.json()["status"] == "queued"
        assert sync_res.json()["task_id"] == "fake-task-123"
        mock_scan.assert_called_once_with(str(proj_id))
