import json
import re
import uuid
from datetime import UTC, datetime
from typing import Any

import httpx
from sqlmodel import Session, col, select

from app.core.config import settings
from app.core.db import engine
from app.models.commit import (
    CommitFileChange,
    GitCommit,
    ProjectFeature,
)
from app.models.project import Project
from app.models.user import User
from app.tasks.celery_app import celery_app

CONVENTIONAL_REGEX = re.compile(
    r"^(?P<type>feat|fix|perf|docs|style|refactor|test|build|ci|chore|revert)(?:\((?P<scope>[^)]+)\))?(?P<breaking>!)?:\s*(?P<subject>.+)$",
    re.IGNORECASE,
)

CATEGORY_MAP = {
    "feat": "Feature",
    "fix": "Bugfix",
    "perf": "Performance",
    "docs": "Documentation",
    "refactor": "Refactor",
    "style": "Infrastructure",
    "test": "Quality",
    "build": "Build & Release",
    "ci": "CI/CD",
    "chore": "Maintenance",
    "revert": "Revert",
}


def parse_conventional_commit(message: str) -> tuple[str | None, str | None, str]:
    """
    Parse a commit message for conventional commit format:
    type(scope): subject
    Returns: (type, scope, subject)
    """
    first_line = message.strip().split("\n")[0].strip()
    match = CONVENTIONAL_REGEX.match(first_line)
    if match:
        c_type = match.group("type").lower()
        c_scope = match.group("scope")
        c_scope = c_scope.lower() if c_scope else None
        subject = match.group("subject").strip()
        return c_type, c_scope, subject

    # Fallback to plain subject
    return None, None, first_line


def _get_project_token(session: Session, project: Project) -> str | None:
    """Retrieve decrypted GitHub token for project workspace owner if available."""
    from app.core.security import decrypt_token
    from app.models.workspace import WorkspaceMember, WorkspaceRole

    owner_member = session.exec(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == project.workspace_id,
            WorkspaceMember.role == WorkspaceRole.OWNER,
        )
    ).first()
    if not owner_member:
        return None
    owner = session.get(User, owner_member.user_id)
    if not owner or not owner.github_access_token_encrypted:
        return None
    try:
        return decrypt_token(owner.github_access_token_encrypted)
    except Exception:
        return None


def cluster_commits_into_features(
    session: Session, project_id: uuid.UUID
) -> list[ProjectFeature]:
    """
    Cluster existing GitCommit records in a project into structured ProjectFeature records.
    Groups commits by conventional scope (e.g. 'auth', 'board', 'sse') or high-level subject tags.
    """
    commits = session.exec(
        select(GitCommit)
        .where(GitCommit.project_id == project_id)
        .order_by(col(GitCommit.committed_at).asc())
    ).all()

    if not commits:
        return []

    # Map features by grouping key: (category, scope or normalized title)
    feature_groups: dict[str, list[GitCommit]] = {}

    for c in commits:
        c_type = c.conventional_type or "feat"
        category = CATEGORY_MAP.get(c_type, "Feature")
        scope = c.conventional_scope

        if scope:
            group_key = f"{category}:{scope}"
        else:
            # Check for issue key in message (e.g. SPRINT-1)
            issue_match = re.search(r"\[?([A-Z0-9]+-\d+)\]?", c.message)
            if issue_match:
                group_key = f"{category}:{issue_match.group(1)}"
            else:
                # Group by first 2 words of subject
                _, _, subject = parse_conventional_commit(c.message)
                words = subject.split()[:2]
                prefix = " ".join(words).lower() if words else "general"
                group_key = f"{category}:{prefix}"

        if group_key not in feature_groups:
            feature_groups[group_key] = []
        feature_groups[group_key].append(c)

    persisted_features: list[ProjectFeature] = []

    for group_key, group_commits in feature_groups.items():
        first_c = group_commits[0]
        last_c = group_commits[-1]
        _, _, sample_subject = parse_conventional_commit(first_c.message)

        category_name, scope_name = (
            group_key.split(":", 1) if ":" in group_key else ("Feature", None)
        )
        if scope_name:
            feature_title = f"{scope_name.title()} Capabilities"
        else:
            feature_title = sample_subject.capitalize()

        # Deduplicate contributors
        contributors = []
        seen_emails = set()
        for c in group_commits:
            if c.author_email not in seen_emails:
                seen_emails.add(c.author_email)
                contributors.append(
                    {
                        "name": c.author_name,
                        "email": c.author_email,
                        "avatar_url": c.author_avatar_url,
                    }
                )

        total_add = sum(c.additions for c in group_commits)
        total_del = sum(c.deletions for c in group_commits)

        # Find existing feature or create new
        feature = session.exec(
            select(ProjectFeature).where(
                ProjectFeature.project_id == project_id,
                ProjectFeature.title == feature_title,
            )
        ).first()

        if not feature:
            feature = ProjectFeature(
                title=feature_title,
                category=category_name,
                scope=scope_name,
                description=f"Developed across {len(group_commits)} commits with {total_add} additions and {total_del} deletions.",
                status="shipped",
                first_commit_at=first_c.committed_at,
                last_commit_at=last_c.committed_at,
                total_commits=len(group_commits),
                total_additions=total_add,
                total_deletions=total_del,
                contributors_json=json.dumps(contributors),
                project_id=project_id,
            )
            session.add(feature)
            session.commit()
            session.refresh(feature)
        else:
            feature.total_commits = len(group_commits)
            feature.total_additions = total_add
            feature.total_deletions = total_del
            feature.first_commit_at = min(feature.first_commit_at, first_c.committed_at)
            feature.last_commit_at = max(feature.last_commit_at, last_c.committed_at)
            feature.contributors_json = json.dumps(contributors)
            session.add(feature)
            session.commit()
            session.refresh(feature)

        # Associate commits with this feature
        for c in group_commits:
            c.feature_id = feature.id
            session.add(c)

        persisted_features.append(feature)

    session.commit()
    return persisted_features


def _invalidate_and_broadcast(project_id: str) -> None:
    """Targeted Redis cache invalidation and SSE broadcast."""
    try:
        import redis

        r = redis.from_url(settings.REDIS_URL, decode_responses=True)
        r.delete(f"gitsprint:cache:project:{project_id}:insights")
        r.delete(f"gitsprint:cache:project:{project_id}:features")
        r.delete(f"gitsprint:cache:project:{project_id}:commits")

        # Broadcast SSE event
        event_payload = {
            "event": "commits_synced",
            "project_id": project_id,
            "timestamp": datetime.now(UTC).isoformat(),
        }
        r.publish(f"gitsprint:events:{project_id}", json.dumps(event_payload))
    except Exception:
        pass


@celery_app.task(
    name="app.tasks.commit_scanner.scan_project_commits",
    bind=True,
    max_retries=3,
    default_retry_delay=10,
)
def scan_project_commits(
    self: Any, project_id: str, max_commits: int = 100
) -> dict[str, Any]:
    """
    Scan and ingest commits from GitHub REST API for a connected project.
    Parses commit metadata, conventional commits, file-level diff stats,
    and clusters commits into features.
    """
    with Session(engine) as session:
        project = session.get(Project, uuid.UUID(project_id))
        if not project or not project.repo_owner or not project.repo_name:
            return {
                "status": "no_repo",
                "detail": "Project repository is not configured",
            }

        token = _get_project_token(session, project)
        headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "GitSprint-Intelligence-Worker",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"

        api_url = f"https://api.github.com/repos/{project.repo_owner}/{project.repo_name}/commits?per_page={max_commits}"

        try:
            with httpx.Client(timeout=15.0) as client:
                res = client.get(api_url, headers=headers)
                if res.status_code == 404:
                    return {
                        "status": "not_found",
                        "detail": "GitHub repository not found or access denied",
                    }
                elif res.status_code in [403, 429]:
                    raise self.retry(countdown=2**self.request.retries)
                elif res.status_code != 200:
                    return {
                        "status": "github_error",
                        "status_code": res.status_code,
                    }

                raw_commits: list[dict[str, Any]] = res.json()
        except (httpx.RequestError, httpx.TimeoutException) as exc:
            raise self.retry(exc=exc, countdown=2**self.request.retries) from exc

        ingested_count = 0

        for item in raw_commits:
            sha = item.get("sha")
            if not sha:
                continue

            commit_info = item.get("commit", {})
            author_info = commit_info.get("author", {})
            gh_author = item.get("author") or {}

            message = commit_info.get("message", "")
            author_name = author_info.get("name") or gh_author.get("login") or "Unknown"
            author_email = author_info.get("email") or "unknown@github.com"
            avatar_url = gh_author.get("avatar_url")
            date_str = author_info.get("date")

            committed_at = (
                datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                if date_str
                else datetime.now(UTC)
            )

            html_url = item.get("html_url") or ""

            c_type, c_scope, _ = parse_conventional_commit(message)

            existing_commit = session.exec(
                select(GitCommit).where(
                    GitCommit.project_id == project.id,
                    GitCommit.sha == sha,
                )
            ).first()

            if not existing_commit:
                git_commit = GitCommit(
                    sha=sha,
                    message=message,
                    author_name=author_name,
                    author_email=author_email,
                    author_avatar_url=avatar_url,
                    committed_at=committed_at,
                    conventional_type=c_type,
                    conventional_scope=c_scope,
                    html_url=html_url,
                    project_id=project.id,
                )
                session.add(git_commit)
                session.commit()
                session.refresh(git_commit)
                ingested_count += 1

                # If commit has files, record in CommitFileChange
                files = item.get("files", [])
                for f in files:
                    fname = f.get("filename", "")
                    if fname:
                        fchange = CommitFileChange(
                            filename=fname,
                            status=f.get("status", "modified"),
                            additions=f.get("additions", 0),
                            deletions=f.get("deletions", 0),
                            changes=f.get("changes", 0),
                            commit_id=git_commit.id,
                            project_id=project.id,
                        )
                        session.add(fchange)
                session.commit()

        # Run feature clustering across scanned commits
        features = cluster_commits_into_features(session, project.id)

        # Invalidate cache and broadcast SSE event
        _invalidate_and_broadcast(str(project.id))

        return {
            "status": "success",
            "project_id": str(project.id),
            "new_commits_ingested": ingested_count,
            "total_commits_found": len(raw_commits),
            "features_count": len(features),
        }
