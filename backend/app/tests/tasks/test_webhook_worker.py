import uuid
from unittest.mock import patch

from sqlmodel import Session

from app.models.column import ColumnCategory, WorkflowColumn
from app.models.issue import Issue
from app.models.project import Project
from app.models.sprint import Sprint, SprintStatus
from app.models.workspace import Workspace
from app.tasks.webhook_worker import (
    extract_closing_issue_numbers,
    extract_issue_identifiers,
    process_github_webhook,
)


def test_extract_issue_identifiers() -> None:
    # From branch name
    res1 = extract_issue_identifiers(branch_name="feature/SPRINT-42-jwt-auth")
    assert res1 == {"SPRINT-42"}

    # From PR title
    res2 = extract_issue_identifiers(
        title="feat(board): implement PRJ-101 drag and drop"
    )
    assert res2 == {"PRJ-101"}

    # From PR body with multiple keys
    res3 = extract_issue_identifiers(
        body="This PR resolves SPRINT-10 and also touches SPRINT-11"
    )
    assert res3 == {"SPRINT-10", "SPRINT-11"}


def test_extract_closing_issue_numbers() -> None:
    text = "This pull request fixes #42 and closes #99. Also refs #10 but that does not close."
    numbers = extract_closing_issue_numbers(text)
    assert numbers == {42, 99}


def test_pr_opened_moves_issue_to_in_review(session: Session) -> None:
    # 1. Setup workspace, project, columns
    workspace = Workspace(name="Acme", slug="acme")
    session.add(workspace)
    session.commit()

    project = Project(
        name="GitSprint",
        key="SPRINT",
        workspace_id=workspace.id,
        repo_owner="best2135",
        repo_name="GitSprint",
        github_repo_id=12345678,
    )
    session.add(project)
    session.commit()

    todo_col = WorkflowColumn(
        name="Todo",
        category=ColumnCategory.UNSTARTED,
        position=1000.0,
        project_id=project.id,
    )
    in_review_col = WorkflowColumn(
        name="In Review",
        category=ColumnCategory.IN_REVIEW,
        position=2000.0,
        project_id=project.id,
    )
    done_col = WorkflowColumn(
        name="Done",
        category=ColumnCategory.COMPLETED,
        position=3000.0,
        project_id=project.id,
    )
    session.add(todo_col)
    session.add(in_review_col)
    session.add(done_col)
    session.commit()

    # 2. Create Issue in Todo column
    issue = Issue(
        title="Add GitHub sync worker",
        identifier="SPRINT-1",
        project_id=project.id,
        column_id=todo_col.id,
        reporter_id=uuid.uuid4(),
    )
    session.add(issue)
    session.commit()
    session.refresh(issue)

    # 3. Simulate GitHub PR "opened" webhook payload linking SPRINT-1 in branch name
    payload = {
        "action": "opened",
        "repository": {
            "id": 12345678,
            "name": "GitSprint",
            "owner": {"login": "best2135"},
        },
        "pull_request": {
            "head": {"ref": "feature/SPRINT-1-github-sync"},
            "title": "feat: add sync worker",
            "body": "Resolves SPRINT-1",
            "merged": False,
        },
    }

    with patch("app.tasks.webhook_worker.engine", session.bind):
        result = process_github_webhook("pull_request", payload)

    assert result["status"] == "processed"
    assert result["affected_issues"] == 1

    session.refresh(issue)
    assert issue.column_id == in_review_col.id
    assert issue.linked_branch_name == "feature/SPRINT-1-github-sync"


def test_pr_merged_moves_issue_to_done_and_updates_sprint(session: Session) -> None:
    # 1. Setup workspace, project, sprint, columns
    workspace = Workspace(name="Acme 2", slug="acme-2")
    session.add(workspace)
    session.commit()

    project = Project(
        name="GitSprint",
        key="SPRINT",
        workspace_id=workspace.id,
        repo_owner="best2135",
        repo_name="GitSprint",
        github_repo_id=99999999,
    )
    session.add(project)
    session.commit()

    sprint = Sprint(
        name="Sprint 1",
        status=SprintStatus.ACTIVE,
        project_id=project.id,
        total_points=8,
        completed_points=0,
    )
    session.add(sprint)
    session.commit()

    in_review_col = WorkflowColumn(
        name="In Review",
        category=ColumnCategory.IN_REVIEW,
        position=2000.0,
        project_id=project.id,
    )
    done_col = WorkflowColumn(
        name="Done",
        category=ColumnCategory.COMPLETED,
        position=3000.0,
        project_id=project.id,
    )
    session.add(in_review_col)
    session.add(done_col)
    session.commit()

    # 2. Create Issue in In Review linked to Sprint with 5 story points
    issue = Issue(
        title="Add Celery burndown worker",
        identifier="SPRINT-2",
        project_id=project.id,
        column_id=in_review_col.id,
        sprint_id=sprint.id,
        story_points=5,
        reporter_id=uuid.uuid4(),
    )
    session.add(issue)
    session.commit()

    # 3. Simulate GitHub PR "closed" with merged=True
    payload = {
        "action": "closed",
        "repository": {
            "id": 99999999,
            "name": "GitSprint",
            "owner": {"login": "best2135"},
        },
        "pull_request": {
            "head": {"ref": "feature/SPRINT-2-burndown"},
            "title": "feat: burndown worker",
            "body": "Fixes SPRINT-2",
            "merged": True,
        },
    }

    with patch("app.tasks.webhook_worker.engine", session.bind):
        result = process_github_webhook("pull_request", payload)

    assert result["status"] == "processed"
    assert result["affected_issues"] == 1

    session.refresh(issue)
    assert issue.column_id == done_col.id
    assert issue.closed_at is not None

    session.refresh(sprint)
    assert sprint.completed_points == 5
