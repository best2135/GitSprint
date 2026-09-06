import uuid
from typing import Any

import httpx
from sqlmodel import Session, col, select

from app.core.db import engine
from app.core.security import decrypt_token
from app.models.issue import Issue, IssueComment
from app.models.project import Project
from app.models.user import User
from app.tasks.celery_app import celery_app


def _get_project_github_token(session: Session, project: Project) -> str | None:
    """Retrieve and decrypt GitHub access token for the project's reporter or admin."""
    statement = select(User).where(col(User.github_access_token_encrypted).is_not(None))
    user = session.exec(statement).first()
    if user and user.github_access_token_encrypted:
        return decrypt_token(user.github_access_token_encrypted)
    return None


@celery_app.task(
    name="app.tasks.outbox_worker.sync_issue_to_github",
    bind=True,
    max_retries=3,
    default_retry_delay=5,
)
def sync_issue_to_github(self: Any, issue_id: str) -> dict[str, Any]:
    """
    Outbox task to sync a newly created GitSprint issue to the GitHub repository.
    """
    with Session(engine) as session:
        issue = session.get(Issue, uuid.UUID(issue_id))
        if not issue:
            return {"status": "not_found"}

        project = session.get(Project, issue.project_id)
        if not project or not project.repo_owner or not project.repo_name:
            return {"status": "no_repo_configured"}

        token = _get_project_github_token(session, project)
        if not token:
            return {"status": "no_github_token"}

        url = f"https://api.github.com/repos/{project.repo_owner}/{project.repo_name}/issues"
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github.v3+json",
        }
        payload = {
            "title": f"[{issue.identifier}] {issue.title}",
            "body": issue.description or "",
        }

        try:
            with httpx.Client() as client:
                res = client.post(url, headers=headers, json=payload, timeout=10.0)
                if res.status_code in [403, 429, 500, 502, 503, 504]:
                    raise self.retry(countdown=2**self.request.retries)

                if res.status_code == 201:
                    data = res.json()
                    issue.github_issue_number = data.get("number")
                    issue.github_issue_id = data.get("id")
                    issue.github_html_url = data.get("html_url")
                    session.add(issue)
                    session.commit()
                    return {
                        "status": "synced",
                        "github_number": issue.github_issue_number,
                    }
                else:
                    return {"status": "github_error", "code": res.status_code}
        except (httpx.RequestError, httpx.TimeoutException) as exc:
            raise self.retry(exc=exc, countdown=2**self.request.retries) from exc


@celery_app.task(
    name="app.tasks.outbox_worker.sync_status_to_github",
    bind=True,
    max_retries=3,
    default_retry_delay=5,
)
def sync_status_to_github(self: Any, issue_id: str, state: str) -> dict[str, Any]:
    """
    Sync issue status change (open or closed) to GitHub.
    """
    with Session(engine) as session:
        issue = session.get(Issue, uuid.UUID(issue_id))
        if not issue or not issue.github_issue_number:
            return {"status": "skipped"}

        project = session.get(Project, issue.project_id)
        if not project or not project.repo_owner or not project.repo_name:
            return {"status": "no_repo"}

        token = _get_project_github_token(session, project)
        if not token:
            return {"status": "no_token"}

        url = f"https://api.github.com/repos/{project.repo_owner}/{project.repo_name}/issues/{issue.github_issue_number}"
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github.v3+json",
        }

        try:
            with httpx.Client() as client:
                res = client.patch(
                    url, headers=headers, json={"state": state}, timeout=10.0
                )
                if res.status_code in [403, 429, 500, 502, 503, 504]:
                    raise self.retry(countdown=2**self.request.retries)
                return {
                    "status": "updated",
                    "github_number": issue.github_issue_number,
                    "state": state,
                }
        except (httpx.RequestError, httpx.TimeoutException) as exc:
            raise self.retry(exc=exc, countdown=2**self.request.retries) from exc


@celery_app.task(
    name="app.tasks.outbox_worker.sync_comment_to_github",
    bind=True,
    max_retries=3,
    default_retry_delay=5,
)
def sync_comment_to_github(self: Any, comment_id: str) -> dict[str, Any]:
    """
    Sync a locally added comment to the corresponding GitHub issue.
    """
    with Session(engine) as session:
        comment = session.get(IssueComment, uuid.UUID(comment_id))
        if not comment:
            return {"status": "not_found"}

        issue = session.get(Issue, comment.issue_id)
        if not issue or not issue.github_issue_number:
            return {"status": "skipped"}

        project = session.get(Project, issue.project_id)
        if not project or not project.repo_owner or not project.repo_name:
            return {"status": "no_repo"}

        token = _get_project_github_token(session, project)
        if not token:
            return {"status": "no_token"}

        url = f"https://api.github.com/repos/{project.repo_owner}/{project.repo_name}/issues/{issue.github_issue_number}/comments"
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github.v3+json",
        }

        try:
            with httpx.Client() as client:
                res = client.post(
                    url, headers=headers, json={"body": comment.content}, timeout=10.0
                )
                if res.status_code == 201:
                    comment.github_comment_id = res.json().get("id")
                    session.add(comment)
                    session.commit()
                    return {
                        "status": "synced",
                        "github_comment_id": comment.github_comment_id,
                    }
                elif res.status_code in [403, 429, 500, 502, 503, 504]:
                    raise self.retry(countdown=2**self.request.retries)
                return {"status": "error", "code": res.status_code}
        except (httpx.RequestError, httpx.TimeoutException) as exc:
            raise self.retry(exc=exc, countdown=2**self.request.retries) from exc
