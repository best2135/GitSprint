import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Query, status
from sqlmodel import func, select

from app.api.deps import CurrentUserDep, RedisDep, SessionDep
from app.core.redis import broadcast_board_event
from app.models.issue import (
    Issue,
    IssueComment,
    IssueCommentCreate,
    IssueCommentPublic,
    IssueCreate,
    IssueMove,
    IssuePublic,
    IssuesPublic,
    IssueSubtask,
    IssueSubtaskCreate,
    IssueSubtaskPublic,
    IssueSubtaskUpdate,
    IssueUpdate,
)
from app.models.project import Project

router = APIRouter()


@router.post("/", response_model=IssuePublic, status_code=status.HTTP_201_CREATED)
async def create_issue(
    session: SessionDep,
    redis: RedisDep,
    issue_in: IssueCreate,
    current_user: CurrentUserDep,
) -> Any:
    """Create a new issue with auto-generated project identifier (e.g. SPRINT-42)."""
    project = session.get(Project, issue_in.project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    # Determine next issue number for project
    count_statement = (
        select(func.count()).select_from(Issue).where(Issue.project_id == project.id)
    )
    current_count = session.exec(count_statement).one()
    identifier = f"{project.key}-{current_count + 1}"

    # Calculate position
    last_issue = session.exec(
        select(Issue)
        .where(Issue.column_id == issue_in.column_id)
        .order_by(Issue.position.desc())  # type: ignore[attr-defined]
    ).first()
    position = (last_issue.position + 1000.0) if last_issue else 1000.0

    issue = Issue(
        title=issue_in.title,
        description=issue_in.description,
        priority=issue_in.priority,
        story_points=issue_in.story_points,
        position=position,
        identifier=identifier,
        project_id=project.id,
        column_id=issue_in.column_id,
        sprint_id=issue_in.sprint_id,
        epic_id=issue_in.epic_id,
        assignee_id=issue_in.assignee_id,
        reporter_id=current_user.id,
        linked_branch_name=issue_in.linked_branch_name,
    )
    session.add(issue)
    session.commit()
    session.refresh(issue)

    await broadcast_board_event(
        redis,
        str(project.id),
        "issue_created",
        {"issue_id": str(issue.id), "identifier": issue.identifier},
    )
    return issue


@router.get("/", response_model=IssuesPublic)
def read_issues(
    session: SessionDep,
    current_user: CurrentUserDep,
    project_id: uuid.UUID = Query(...),
    sprint_id: uuid.UUID | None = Query(default=None),
    column_id: uuid.UUID | None = Query(default=None),
    assignee_id: uuid.UUID | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
) -> Any:
    """List issues filtered by project, sprint, column, or assignee."""
    filters = [Issue.project_id == project_id]
    if sprint_id is not None:
        filters.append(Issue.sprint_id == sprint_id)
    if column_id is not None:
        filters.append(Issue.column_id == column_id)
    if assignee_id is not None:
        filters.append(Issue.assignee_id == assignee_id)

    count_statement = select(func.count()).select_from(Issue).where(*filters)
    count = session.exec(count_statement).one()

    statement = (
        select(Issue)
        .where(*filters)
        .order_by(Issue.position)  # type: ignore[arg-type]
        .offset(skip)
        .limit(limit)
    )
    issues = session.exec(statement).all()

    return IssuesPublic(
        data=[IssuePublic.model_validate(i) for i in issues],
        count=count,
    )


@router.get("/{issue_id}", response_model=IssuePublic)
def get_issue(
    issue_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> Any:
    """Get single issue by ID."""
    issue = session.get(Issue, issue_id)
    if not issue:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found",
        )
    return issue


@router.patch("/{issue_id}", response_model=IssuePublic)
async def update_issue(
    issue_id: uuid.UUID,
    session: SessionDep,
    redis: RedisDep,
    issue_in: IssueUpdate,
    current_user: CurrentUserDep,
) -> Any:
    """Update issue attributes."""
    issue = session.get(Issue, issue_id)
    if not issue:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found",
        )

    if issue_in.title is not None:
        issue.title = issue_in.title
    if issue_in.description is not None:
        issue.description = issue_in.description
    if issue_in.priority is not None:
        issue.priority = issue_in.priority
    if issue_in.story_points is not None:
        issue.story_points = issue_in.story_points
    if issue_in.column_id is not None:
        issue.column_id = issue_in.column_id
    if issue_in.sprint_id is not None:
        issue.sprint_id = issue_in.sprint_id
    if issue_in.epic_id is not None:
        issue.epic_id = issue_in.epic_id
    if issue_in.assignee_id is not None:
        issue.assignee_id = issue_in.assignee_id
    if issue_in.linked_branch_name is not None:
        issue.linked_branch_name = issue_in.linked_branch_name

    session.add(issue)
    session.commit()
    session.refresh(issue)

    await broadcast_board_event(
        redis,
        str(issue.project_id),
        "issue_updated",
        {"issue_id": str(issue.id)},
    )
    return issue


@router.patch("/{issue_id}/move", response_model=IssuePublic)
async def move_issue(
    issue_id: uuid.UUID,
    session: SessionDep,
    redis: RedisDep,
    move_in: IssueMove,
    current_user: CurrentUserDep,
) -> Any:
    """Move issue card to new column and float position for drag-and-drop."""
    issue = session.get(Issue, issue_id)
    if not issue:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found",
        )

    issue.column_id = move_in.column_id
    issue.position = move_in.position
    session.add(issue)
    session.commit()
    session.refresh(issue)

    # Invalidate Redis board cache and broadcast real-time event to all subscribers
    await broadcast_board_event(
        redis,
        str(issue.project_id),
        "issue_moved",
        {
            "issue_id": str(issue.id),
            "column_id": str(issue.column_id),
            "position": issue.position,
        },
    )
    return issue


@router.delete("/{issue_id}")
async def delete_issue(
    issue_id: uuid.UUID,
    session: SessionDep,
    redis: RedisDep,
    current_user: CurrentUserDep,
) -> dict[str, str]:
    """Delete an issue."""
    issue = session.get(Issue, issue_id)
    if not issue:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found",
        )

    project_id = str(issue.project_id)
    session.delete(issue)
    session.commit()

    await broadcast_board_event(
        redis,
        project_id,
        "issue_deleted",
        {"issue_id": str(issue_id)},
    )
    return {"message": "Issue deleted successfully"}


# --- Subtasks ---


@router.post(
    "/{issue_id}/subtasks",
    response_model=IssueSubtaskPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_subtask(
    issue_id: uuid.UUID,
    session: SessionDep,
    subtask_in: IssueSubtaskCreate,
    current_user: CurrentUserDep,
) -> Any:
    """Add a subtask to an issue."""
    subtask = IssueSubtask(
        title=subtask_in.title,
        position=subtask_in.position or 1000.0,
        issue_id=issue_id,
    )
    session.add(subtask)
    session.commit()
    session.refresh(subtask)
    return subtask


@router.patch("/subtasks/{subtask_id}", response_model=IssueSubtaskPublic)
def update_subtask(
    subtask_id: uuid.UUID,
    session: SessionDep,
    subtask_in: IssueSubtaskUpdate,
    current_user: CurrentUserDep,
) -> Any:
    """Toggle or update a subtask."""
    subtask = session.get(IssueSubtask, subtask_id)
    if not subtask:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subtask not found",
        )

    if subtask_in.title is not None:
        subtask.title = subtask_in.title
    if subtask_in.completed is not None:
        subtask.completed = subtask_in.completed
    if subtask_in.position is not None:
        subtask.position = subtask_in.position

    session.add(subtask)
    session.commit()
    session.refresh(subtask)
    return subtask


# --- Comments ---


@router.post(
    "/{issue_id}/comments",
    response_model=IssueCommentPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_comment(
    issue_id: uuid.UUID,
    session: SessionDep,
    comment_in: IssueCommentCreate,
    current_user: CurrentUserDep,
) -> Any:
    """Add a discussion comment to an issue."""
    comment = IssueComment(
        content=comment_in.content,
        issue_id=issue_id,
        author_id=current_user.id,
    )
    session.add(comment)
    session.commit()
    session.refresh(comment)
    return comment


@router.get("/{issue_id}/comments", response_model=list[IssueCommentPublic])
def list_comments(
    issue_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> Any:
    """List comments for an issue."""
    statement = (
        select(IssueComment)
        .where(IssueComment.issue_id == issue_id)
        .order_by(IssueComment.created_at)  # type: ignore[arg-type]
    )
    comments = session.exec(statement).all()
    return comments
