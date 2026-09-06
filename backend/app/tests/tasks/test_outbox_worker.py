import uuid
from unittest.mock import MagicMock, patch

from sqlmodel import Session

from app.models.issue import Issue, IssueComment
from app.models.project import Project
from app.models.user import User
from app.models.workspace import Workspace
from app.tasks.outbox_worker import (
    sync_comment_to_github,
    sync_issue_to_github,
    sync_status_to_github,
)


def test_sync_issue_not_found(session: Session) -> None:
    with patch("app.tasks.outbox_worker.engine", session.bind):
        res = sync_issue_to_github(str(uuid.uuid4()))
        assert res["status"] == "not_found"


def test_sync_issue_no_repo(session: Session, normal_user: User) -> None:
    ws = Workspace(
        name="WS", slug=f"ws-{uuid.uuid4().hex[:6]}", owner_id=normal_user.id
    )
    session.add(ws)
    session.commit()

    proj = Project(name="Proj", key="PRJ", workspace_id=ws.id)
    session.add(proj)
    session.commit()

    issue = Issue(
        title="Issue",
        project_id=proj.id,
        column_id=uuid.uuid4(),
        reporter_id=normal_user.id,
        identifier="PRJ-1",
    )
    session.add(issue)
    session.commit()

    with patch("app.tasks.outbox_worker.engine", session.bind):
        res = sync_issue_to_github(str(issue.id))
        assert res["status"] == "no_repo_configured"


def test_sync_issue_success(session: Session, normal_user: User) -> None:
    ws = Workspace(
        name="WS", slug=f"ws-{uuid.uuid4().hex[:6]}", owner_id=normal_user.id
    )
    session.add(ws)
    session.commit()

    proj = Project(
        name="Proj",
        key="PRJ",
        workspace_id=ws.id,
        repo_owner="best2135",
        repo_name="GitSprint",
    )
    session.add(proj)
    session.commit()

    issue = Issue(
        title="Issue with GitHub sync",
        project_id=proj.id,
        column_id=uuid.uuid4(),
        reporter_id=normal_user.id,
        identifier="PRJ-2",
    )
    session.add(issue)
    session.commit()

    mock_resp = MagicMock()
    mock_resp.status_code = 201
    mock_resp.json.return_value = {
        "number": 42,
        "id": 12345,
        "html_url": "https://github.com/best2135/GitSprint/issues/42",
    }

    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.post.return_value = mock_resp

    with (
        patch("app.tasks.outbox_worker.engine", session.bind),
        patch(
            "app.tasks.outbox_worker._get_project_github_token",
            return_value="ghp_dummytoken",
        ),
        patch("httpx.Client", return_value=mock_client),
    ):
        res = sync_issue_to_github(str(issue.id))
        assert res["status"] == "synced"
        assert res["github_number"] == 42


def test_sync_status_to_github_closed(session: Session, normal_user: User) -> None:
    ws = Workspace(
        name="WS", slug=f"ws-{uuid.uuid4().hex[:6]}", owner_id=normal_user.id
    )
    session.add(ws)
    session.commit()

    proj = Project(
        name="Proj",
        key="PRJ",
        workspace_id=ws.id,
        repo_owner="best2135",
        repo_name="GitSprint",
    )
    session.add(proj)
    session.commit()

    issue = Issue(
        title="Completed Issue",
        project_id=proj.id,
        column_id=uuid.uuid4(),
        reporter_id=normal_user.id,
        identifier="PRJ-3",
        github_issue_number=42,
    )
    session.add(issue)
    session.commit()

    mock_resp = MagicMock()
    mock_resp.status_code = 200

    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.patch.return_value = mock_resp

    with (
        patch("app.tasks.outbox_worker.engine", session.bind),
        patch(
            "app.tasks.outbox_worker._get_project_github_token",
            return_value="ghp_dummytoken",
        ),
        patch("httpx.Client", return_value=mock_client),
    ):
        res = sync_status_to_github(str(issue.id), state="closed")
        assert res["status"] == "updated"
        assert res["state"] == "closed"


def test_sync_comment_to_github(session: Session, normal_user: User) -> None:
    ws = Workspace(
        name="WS", slug=f"ws-{uuid.uuid4().hex[:6]}", owner_id=normal_user.id
    )
    session.add(ws)
    session.commit()

    proj = Project(
        name="Proj",
        key="PRJ",
        workspace_id=ws.id,
        repo_owner="best2135",
        repo_name="GitSprint",
    )
    session.add(proj)
    session.commit()

    issue = Issue(
        title="Issue for Comment",
        project_id=proj.id,
        column_id=uuid.uuid4(),
        reporter_id=normal_user.id,
        identifier="PRJ-4",
        github_issue_number=42,
    )
    session.add(issue)
    session.commit()

    comment = IssueComment(
        issue_id=issue.id,
        author_id=normal_user.id,
        content="Syncing comment to github",
    )
    session.add(comment)
    session.commit()

    mock_resp = MagicMock()
    mock_resp.status_code = 201
    mock_resp.json.return_value = {"id": 999}

    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.post.return_value = mock_resp

    with (
        patch("app.tasks.outbox_worker.engine", session.bind),
        patch(
            "app.tasks.outbox_worker._get_project_github_token",
            return_value="ghp_dummytoken",
        ),
        patch("httpx.Client", return_value=mock_client),
    ):
        res = sync_comment_to_github(str(comment.id))
        assert res["status"] == "synced"
        assert res["github_comment_id"] == 999
