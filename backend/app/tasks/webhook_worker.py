import json
import re
from datetime import UTC, datetime
from typing import Any

import redis
from sqlmodel import Session, col, select

from app.core.config import settings
from app.core.db import engine
from app.models.column import ColumnCategory, WorkflowColumn
from app.models.commit import CommitFileChange, GitCommit
from app.models.issue import Issue
from app.models.project import Project
from app.models.sprint import Sprint, SprintStatus
from app.tasks.celery_app import celery_app
from app.tasks.commit_scanner import (
    cluster_commits_into_features,
    parse_conventional_commit,
)

# Regex pattern matching project ticket identifiers like SPRINT-42 or PRJ-101
IDENTIFIER_PATTERN = re.compile(r"\b([A-Z]{2,10}-\d+)\b", re.IGNORECASE)
# Regex pattern matching GitHub-style issue closing keywords: "fixes #12", "closes #42"
CLOSES_NUMBER_PATTERN = re.compile(
    r"(?:close|closes|closed|fix|fixes|fixed|resolve|resolves|resolved)\s+#(\d+)",
    re.IGNORECASE,
)


def extract_issue_identifiers(
    branch_name: str | None = None,
    title: str | None = None,
    body: str | None = None,
) -> set[str]:
    """
    Extract issue keys (e.g. 'SPRINT-42') from PR branch name, title, and body.
    """
    found: set[str] = set()
    for text in [branch_name, title, body]:
        if text:
            matches = IDENTIFIER_PATTERN.findall(text)
            for m in matches:
                found.add(m.upper())
    return found


def extract_closing_issue_numbers(text: str | None) -> set[int]:
    """
    Extract issue numbers targeted by 'fixes #12' or 'closes #42'.
    """
    if not text:
        return set()
    matches = CLOSES_NUMBER_PATTERN.findall(text)
    return {int(num) for num in matches}


def _publish_live_event(project_id: str, event_type: str, data: dict[str, Any]) -> None:
    """Publish real-time event to Redis for Server-Sent Events (SSE) streaming."""
    try:
        r = redis.from_url(settings.REDIS_URL)
        channel = f"gitsprint:events:{project_id}"
        message = json.dumps({"event": event_type, "data": data})
        r.publish(channel, message)
        # Also invalidate cache
        r.delete(f"gitsprint:cache:board:{project_id}")
    except Exception:
        # Fallback cleanly if Redis is momentarily unavailable in offline unit tests
        pass


@celery_app.task(name="app.tasks.webhook_worker.process_github_webhook", bind=True)
def process_github_webhook(
    self: Any, event_type: str, payload: dict[str, Any]
) -> dict[str, Any]:
    """
    Main Celery worker task for processing GitHub webhook payloads idempotently.
    Automates Kanban column moves based on Pull Request and Issue lifecycle events.
    """
    repository = payload.get("repository", {})
    repo_id = repository.get("id")
    repo_name = repository.get("name")
    repo_owner = repository.get("owner", {}).get("login")

    with Session(engine) as session:
        # Find matching Project
        project: Project | None = None
        if repo_id:
            project = session.exec(
                select(Project).where(Project.github_repo_id == repo_id)
            ).first()
        if not project and repo_owner and repo_name:
            project = session.exec(
                select(Project).where(
                    Project.repo_owner == repo_owner,
                    Project.repo_name == repo_name,
                )
            ).first()

        if not project:
            return {
                "status": "ignored",
                "reason": "No linked project found for repository",
            }

        # Fetch project columns
        columns = session.exec(
            select(WorkflowColumn).where(WorkflowColumn.project_id == project.id)
        ).all()

        in_review_col = next(
            (
                c
                for c in columns
                if c.category == ColumnCategory.IN_REVIEW
                or c.name.lower() == "in review"
            ),
            None,
        )
        done_col = next(
            (
                c
                for c in columns
                if c.category == ColumnCategory.COMPLETED or c.name.lower() == "done"
            ),
            None,
        )
        in_progress_col = next(
            (
                c
                for c in columns
                if c.category == ColumnCategory.STARTED
                or c.name.lower() == "in progress"
            ),
            None,
        )
        todo_col = next(
            (
                c
                for c in columns
                if c.category == ColumnCategory.UNSTARTED or c.name.lower() == "todo"
            ),
            None,
        )

        affected_issues: list[Issue] = []

        # --- Handle Pull Request Events ---
        if event_type == "pull_request":
            action = payload.get("action")
            pr = payload.get("pull_request", {})
            merged = pr.get("merged", False)
            branch = pr.get("head", {}).get("ref", "")
            title = pr.get("title", "")
            body = pr.get("body", "")

            # Identify target issues
            identifiers = extract_issue_identifiers(branch, title, body)
            closing_numbers = extract_closing_issue_numbers(body)

            target_issues: list[Issue] = []
            if identifiers:
                matched = session.exec(
                    select(Issue).where(
                        Issue.project_id == project.id,
                        col(Issue.identifier).in_(identifiers),
                    )
                ).all()
                target_issues.extend(matched)

            if closing_numbers:
                num_matched = session.exec(
                    select(Issue).where(
                        Issue.project_id == project.id,
                        col(Issue.github_issue_number).in_(closing_numbers),
                    )
                ).all()
                for i in num_matched:
                    if i not in target_issues:
                        target_issues.append(i)

            for issue in target_issues:
                # Link branch name if empty
                if not issue.linked_branch_name and branch:
                    issue.linked_branch_name = branch

                if action in ["opened", "reopened"] and in_review_col:
                    issue.column_id = in_review_col.id
                    issue.closed_at = None
                    session.add(issue)
                    affected_issues.append(issue)

                elif action == "closed" and merged and done_col:
                    issue.column_id = done_col.id
                    issue.closed_at = datetime.now(UTC)
                    session.add(issue)
                    affected_issues.append(issue)

                    # Update sprint completed points if linked to active sprint
                    if issue.sprint_id and issue.story_points:
                        sprint = session.get(Sprint, issue.sprint_id)
                        if sprint and sprint.status == SprintStatus.ACTIVE:
                            sprint.completed_points += issue.story_points
                            session.add(sprint)

                elif action == "closed" and not merged:
                    # Revert to In Progress or Todo
                    fallback_col = in_progress_col or todo_col
                    if fallback_col:
                        issue.column_id = fallback_col.id
                        session.add(issue)
                        affected_issues.append(issue)

        # --- Handle Issue Events ---
        elif event_type == "issues":
            action = payload.get("action")
            gh_issue = payload.get("issue", {})
            gh_num = gh_issue.get("number")

            if gh_num:
                matched_issue = session.exec(
                    select(Issue).where(
                        Issue.project_id == project.id,
                        Issue.github_issue_number == gh_num,
                    )
                ).first()

                if matched_issue:
                    if action in ["closed"] and done_col:
                        matched_issue.column_id = done_col.id
                        matched_issue.closed_at = datetime.now(UTC)
                        session.add(matched_issue)
                        affected_issues.append(matched_issue)
                    elif action in ["reopened"] and todo_col:
                        matched_issue.column_id = todo_col.id
                        matched_issue.closed_at = None
                        session.add(matched_issue)
                        affected_issues.append(matched_issue)

        # --- Handle Push Events (Commit Scanning & Feature Ingestion) ---
        elif event_type == "push":
            commits_list = payload.get("commits", [])
            if not commits_list and payload.get("head_commit"):
                commits_list = [payload.get("head_commit")]

            new_commits_count = 0
            for item in commits_list:
                sha = item.get("id") or item.get("sha")
                if not sha:
                    continue

                existing_commit = session.exec(
                    select(GitCommit).where(
                        GitCommit.project_id == project.id,
                        GitCommit.sha == sha,
                    )
                ).first()

                if existing_commit:
                    continue

                message = item.get("message", "")
                author_info = item.get("author", {})
                author_name = (
                    author_info.get("name") or author_info.get("username") or "Unknown"
                )
                author_email = author_info.get("email") or "unknown@github.com"
                html_url = item.get("url") or ""
                date_str = item.get("timestamp")
                committed_at = (
                    datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                    if date_str
                    else datetime.now(UTC)
                )

                c_type, c_scope, _ = parse_conventional_commit(message)

                added_files = item.get("added", [])
                modified_files = item.get("modified", [])
                removed_files = item.get("removed", [])
                total_files_count = (
                    len(added_files) + len(modified_files) + len(removed_files)
                )

                git_commit = GitCommit(
                    sha=sha,
                    message=message,
                    author_name=author_name,
                    author_email=author_email,
                    author_avatar_url=None,
                    committed_at=committed_at,
                    conventional_type=c_type,
                    conventional_scope=c_scope,
                    html_url=html_url,
                    files_changed_count=total_files_count,
                    project_id=project.id,
                )
                session.add(git_commit)
                session.commit()
                session.refresh(git_commit)
                new_commits_count += 1

                for fname in added_files:
                    session.add(
                        CommitFileChange(
                            filename=fname,
                            status="added",
                            additions=0,
                            deletions=0,
                            changes=0,
                            commit_id=git_commit.id,
                            project_id=project.id,
                        )
                    )
                for fname in modified_files:
                    session.add(
                        CommitFileChange(
                            filename=fname,
                            status="modified",
                            additions=0,
                            deletions=0,
                            changes=0,
                            commit_id=git_commit.id,
                            project_id=project.id,
                        )
                    )
                for fname in removed_files:
                    session.add(
                        CommitFileChange(
                            filename=fname,
                            status="removed",
                            additions=0,
                            deletions=0,
                            changes=0,
                            commit_id=git_commit.id,
                            project_id=project.id,
                        )
                    )
                session.commit()

            if new_commits_count > 0:
                cluster_commits_into_features(session, project.id)
                try:
                    r = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)
                    r.delete(f"gitsprint:cache:project:{project.id}:insights")
                    r.delete(f"gitsprint:cache:project:{project.id}:features")
                    r.delete(f"gitsprint:cache:project:{project.id}:commits")
                except Exception:
                    pass

                _publish_live_event(
                    project_id=str(project.id),
                    event_type="commits_synced",
                    data={
                        "synced_commits": new_commits_count,
                        "ref": payload.get("ref"),
                    },
                )

        session.commit()

        # Publish real-time live events and invalidate cache
        if affected_issues:
            _publish_live_event(
                project_id=str(project.id),
                event_type="board_update",
                data={
                    "event_type": event_type,
                    "updated_issue_ids": [str(i.id) for i in affected_issues],
                },
            )

        return {
            "status": "processed",
            "project_id": str(project.id),
            "affected_issues": len(affected_issues),
        }
