import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Query, status
from sqlmodel import func, select

from app.api.deps import CurrentUserDep, RedisDep, SessionDep
from app.core.redis import get_cached_board, set_cached_board
from app.models.board import BoardColumnWithIssues, BoardPublic
from app.models.column import (
    ColumnCategory,
    GitHubMappedState,
    WorkflowColumn,
    WorkflowColumnPublic,
)
from app.models.issue import Issue, IssuePublic
from app.models.project import (
    Project,
    ProjectCreate,
    ProjectPublic,
    ProjectsPublic,
    ProjectUpdate,
)
from app.models.sprint import Sprint, SprintPublic, SprintStatus
from app.models.workspace import WorkspaceMember

router = APIRouter()


@router.post("/", response_model=ProjectPublic, status_code=status.HTTP_201_CREATED)
def create_project(
    session: SessionDep,
    project_in: ProjectCreate,
    current_user: CurrentUserDep,
) -> Any:
    """Create a new project in a workspace and auto-generate default workflow columns."""
    # Verify user has access to workspace
    member = session.exec(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == project_in.workspace_id,
            WorkspaceMember.user_id == current_user.id,
        )
    ).first()
    if not member and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this workspace",
        )

    # Key must be uppercase
    project = Project(
        name=project_in.name,
        key=project_in.key.upper(),
        description=project_in.description,
        workspace_id=project_in.workspace_id,
        repo_owner=project_in.repo_owner,
        repo_name=project_in.repo_name,
    )
    session.add(project)
    session.commit()
    session.refresh(project)

    # Seed default columns: Backlog, Todo, In Progress, In Review, Done
    default_columns = [
        WorkflowColumn(
            name="Backlog",
            category=ColumnCategory.BACKLOG,
            position=1000.0,
            project_id=project.id,
            github_state=GitHubMappedState.NONE,
        ),
        WorkflowColumn(
            name="Todo",
            category=ColumnCategory.UNSTARTED,
            position=2000.0,
            project_id=project.id,
            github_state=GitHubMappedState.OPEN,
        ),
        WorkflowColumn(
            name="In Progress",
            category=ColumnCategory.STARTED,
            position=3000.0,
            project_id=project.id,
            github_state=GitHubMappedState.OPEN,
        ),
        WorkflowColumn(
            name="In Review",
            category=ColumnCategory.IN_REVIEW,
            position=4000.0,
            project_id=project.id,
            github_state=GitHubMappedState.OPEN,
        ),
        WorkflowColumn(
            name="Done",
            category=ColumnCategory.COMPLETED,
            position=5000.0,
            project_id=project.id,
            github_state=GitHubMappedState.CLOSED,
        ),
    ]
    for col in default_columns:
        session.add(col)
    session.commit()

    return project


@router.get("/", response_model=ProjectsPublic)
def read_projects(
    session: SessionDep,
    current_user: CurrentUserDep,
    workspace_id: uuid.UUID = Query(...),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
) -> Any:
    """List projects in a workspace."""
    count_statement = (
        select(func.count())
        .select_from(Project)
        .where(Project.workspace_id == workspace_id)
    )
    count = session.exec(count_statement).one()

    statement = (
        select(Project)
        .where(Project.workspace_id == workspace_id)
        .offset(skip)
        .limit(limit)
    )
    projects = session.exec(statement).all()

    return ProjectsPublic(
        data=[ProjectPublic.model_validate(p) for p in projects],
        count=count,
    )


@router.get("/{project_id}", response_model=ProjectPublic)
def get_project(
    project_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> Any:
    """Get single project by ID."""
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    return project


@router.patch("/{project_id}", response_model=ProjectPublic)
def update_project(
    project_id: uuid.UUID,
    session: SessionDep,
    project_in: ProjectUpdate,
    current_user: CurrentUserDep,
) -> Any:
    """Update project details."""
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    if project_in.name is not None:
        project.name = project_in.name
    if project_in.description is not None:
        project.description = project_in.description
    if project_in.repo_owner is not None:
        project.repo_owner = project_in.repo_owner
    if project_in.repo_name is not None:
        project.repo_name = project_in.repo_name

    session.add(project)
    session.commit()
    session.refresh(project)
    return project


@router.get("/{project_id}/board", response_model=BoardPublic)
async def get_project_board(
    project_id: uuid.UUID,
    session: SessionDep,
    redis: RedisDep,
    current_user: CurrentUserDep,
) -> Any:
    """
    Get full Kanban board state with Redis cache-aside optimization.
    Returns columns with nested ordered issues and active sprint.
    """
    project_str = str(project_id)
    cached = await get_cached_board(redis, project_str)
    if cached:
        return BoardPublic.model_validate(cached)

    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    # Fetch columns ordered by position
    columns = session.exec(
        select(WorkflowColumn)
        .where(WorkflowColumn.project_id == project_id)
        .order_by(WorkflowColumn.position)  # type: ignore[arg-type]
    ).all()

    # Fetch active sprint if any
    active_sprint = session.exec(
        select(Sprint).where(
            Sprint.project_id == project_id,
            Sprint.status == SprintStatus.ACTIVE,
        )
    ).first()

    # Assemble columns with issues
    board_columns: list[BoardColumnWithIssues] = []
    for col in columns:
        issues = session.exec(
            select(Issue).where(Issue.column_id == col.id).order_by(Issue.position)  # type: ignore[arg-type]
        ).all()
        board_columns.append(
            BoardColumnWithIssues(
                column=WorkflowColumnPublic.model_validate(col),
                issues=[IssuePublic.model_validate(i) for i in issues],
            )
        )

    board_response = BoardPublic(
        project=ProjectPublic.model_validate(project),
        columns=board_columns,
        active_sprint=SprintPublic.model_validate(active_sprint)
        if active_sprint
        else None,
    )

    # Cache in Redis with 1-hour TTL
    await set_cached_board(redis, project_str, board_response.model_dump(mode="json"))

    return board_response
