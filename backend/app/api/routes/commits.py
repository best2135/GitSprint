import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Query, status
from sqlmodel import col, func, select

from app.api.deps import CurrentUserDep, SessionDep
from app.models.commit import GitCommit, GitCommitPublic, GitCommitsPublic
from app.models.project import Project
from app.models.workspace import WorkspaceMember
from app.tasks.commit_scanner import scan_project_commits

router = APIRouter()


def _verify_project_access(
    session: SessionDep, project_id: uuid.UUID, current_user: CurrentUserDep
) -> Project:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    member = session.exec(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == project.workspace_id,
            WorkspaceMember.user_id == current_user.id,
        )
    ).first()
    if not member and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this workspace",
        )
    return project


@router.get("/{project_id}/commits", response_model=GitCommitsPublic)
def get_project_commits(
    project_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUserDep,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    category: str | None = Query(default=None),
    scope: str | None = Query(default=None),
    search: str | None = Query(default=None),
) -> Any:
    """List commits for a project with optional filters and pagination."""
    _verify_project_access(session, project_id, current_user)

    query = select(GitCommit).where(GitCommit.project_id == project_id)

    if category:
        query = query.where(GitCommit.conventional_type == category.lower())
    if scope:
        query = query.where(GitCommit.conventional_scope == scope.lower())
    if search:
        search_pattern = f"%{search}%"
        query = query.where(
            col(GitCommit.message).ilike(search_pattern)
            | col(GitCommit.sha).ilike(search_pattern)
            | col(GitCommit.author_name).ilike(search_pattern)
        )

    count_query = select(func.count()).select_from(query.subquery())
    total = session.exec(count_query).one()

    query = query.order_by(col(GitCommit.committed_at).desc()).offset(skip).limit(limit)
    commits = session.exec(query).all()

    return GitCommitsPublic(
        data=[GitCommitPublic.model_validate(c) for c in commits],
        count=total,
    )


@router.post("/{project_id}/commits/sync", status_code=status.HTTP_202_ACCEPTED)
def trigger_commit_sync(
    project_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> dict[str, Any]:
    """Trigger background Celery task to scan and sync commits from GitHub."""
    project = _verify_project_access(session, project_id, current_user)

    if not project.repo_owner or not project.repo_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Project does not have a GitHub repository connected",
        )

    task = scan_project_commits.delay(str(project_id))

    return {
        "status": "queued",
        "task_id": str(task.id),
        "project_id": str(project_id),
        "message": f"Syncing commits for {project.repo_owner}/{project.repo_name}",
    }
