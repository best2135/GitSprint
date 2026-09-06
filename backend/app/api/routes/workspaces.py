import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Query, status
from sqlmodel import func, select

from app.api.deps import CurrentUserDep, SessionDep
from app.models.workspace import (
    Workspace,
    WorkspaceCreate,
    WorkspaceMember,
    WorkspaceMemberCreate,
    WorkspaceMemberPublic,
    WorkspaceMembersPublic,
    WorkspacePublic,
    WorkspaceRole,
    WorkspacesPublic,
    WorkspaceUpdate,
)

router = APIRouter()


@router.post("/", response_model=WorkspacePublic, status_code=status.HTTP_201_CREATED)
def create_workspace(
    session: SessionDep,
    workspace_in: WorkspaceCreate,
    current_user: CurrentUserDep,
) -> Any:
    """Create a new workspace and assign current user as OWNER."""
    # Check if slug exists
    existing = session.exec(
        select(Workspace).where(Workspace.slug == workspace_in.slug)
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A workspace with this slug already exists",
        )

    workspace = Workspace.model_validate(workspace_in)
    session.add(workspace)
    session.commit()
    session.refresh(workspace)

    # Assign current user as owner
    member = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=current_user.id,
        role=WorkspaceRole.OWNER,
    )
    session.add(member)
    session.commit()

    return workspace


@router.get("/", response_model=WorkspacesPublic)
def read_workspaces(
    session: SessionDep,
    current_user: CurrentUserDep,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
) -> Any:
    """List workspaces where current user is a member."""
    # Find all workspace IDs for user
    member_statement = select(WorkspaceMember.workspace_id).where(
        WorkspaceMember.user_id == current_user.id
    )
    workspace_ids = session.exec(member_statement).all()

    if not workspace_ids:
        return WorkspacesPublic(data=[], count=0)

    count_statement = (
        select(func.count())
        .select_from(Workspace)
        .where(Workspace.id.in_(workspace_ids))  # type: ignore[attr-defined]
    )
    count = session.exec(count_statement).one()

    statement = (
        select(Workspace)
        .where(Workspace.id.in_(workspace_ids))  # type: ignore[attr-defined]
        .offset(skip)
        .limit(limit)
    )
    workspaces = session.exec(statement).all()

    return WorkspacesPublic(
        data=[WorkspacePublic.model_validate(w) for w in workspaces],
        count=count,
    )


@router.get("/{workspace_id}", response_model=WorkspacePublic)
def get_workspace(
    workspace_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> Any:
    """Get single workspace details."""
    member = session.exec(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == current_user.id,
        )
    ).first()
    if not member and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this workspace",
        )

    workspace = session.get(Workspace, workspace_id)
    if not workspace:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found",
        )
    return workspace


@router.patch("/{workspace_id}", response_model=WorkspacePublic)
def update_workspace(
    workspace_id: uuid.UUID,
    session: SessionDep,
    workspace_in: WorkspaceUpdate,
    current_user: CurrentUserDep,
) -> Any:
    """Update workspace details (Owner or Admin only)."""
    member = session.exec(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == current_user.id,
        )
    ).first()
    if (
        not member or member.role not in [WorkspaceRole.OWNER, WorkspaceRole.ADMIN]
    ) and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only workspace owners or admins can modify workspace settings",
        )

    workspace = session.get(Workspace, workspace_id)
    if not workspace:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found",
        )

    if workspace_in.name is not None:
        workspace.name = workspace_in.name
    if workspace_in.description is not None:
        workspace.description = workspace_in.description

    session.add(workspace)
    session.commit()
    session.refresh(workspace)
    return workspace


@router.post(
    "/{workspace_id}/members",
    response_model=WorkspaceMemberPublic,
    status_code=status.HTTP_201_CREATED,
)
def add_workspace_member(
    workspace_id: uuid.UUID,
    session: SessionDep,
    member_in: WorkspaceMemberCreate,
    current_user: CurrentUserDep,
) -> Any:
    """Add a user as a member to a workspace."""
    requester = session.exec(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == current_user.id,
        )
    ).first()
    if (
        not requester
        or requester.role not in [WorkspaceRole.OWNER, WorkspaceRole.ADMIN]
    ) and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only workspace owners or admins can add members",
        )

    existing = session.exec(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == member_in.user_id,
        )
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is already a member of this workspace",
        )

    member = WorkspaceMember(
        workspace_id=workspace_id,
        user_id=member_in.user_id,
        role=member_in.role,
    )
    session.add(member)
    session.commit()
    session.refresh(member)
    return member


@router.get("/{workspace_id}/members", response_model=WorkspaceMembersPublic)
def list_workspace_members(
    workspace_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> Any:
    """List members of a workspace."""
    statement = select(WorkspaceMember).where(
        WorkspaceMember.workspace_id == workspace_id
    )
    members = session.exec(statement).all()
    return WorkspaceMembersPublic(
        data=[WorkspaceMemberPublic.model_validate(m) for m in members],
        count=len(members),
    )
