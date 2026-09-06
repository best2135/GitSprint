import uuid
from datetime import UTC, datetime
from enum import StrEnum

from sqlmodel import Field, SQLModel


class WorkspaceRole(StrEnum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"


# --- Workspace Schemas ---


class WorkspaceBase(SQLModel):
    name: str = Field(min_length=1, max_length=100)
    slug: str = Field(min_length=1, max_length=100, index=True, unique=True)
    description: str | None = Field(default=None, max_length=500)


class Workspace(WorkspaceBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class WorkspaceCreate(WorkspaceBase):
    pass


class WorkspaceUpdate(SQLModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None


class WorkspacePublic(WorkspaceBase):
    id: uuid.UUID
    created_at: datetime


class WorkspacesPublic(SQLModel):
    data: list[WorkspacePublic]
    count: int


# --- Workspace Member Schemas ---


class WorkspaceMemberBase(SQLModel):
    role: WorkspaceRole = Field(default=WorkspaceRole.MEMBER)


class WorkspaceMember(WorkspaceMemberBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    workspace_id: uuid.UUID = Field(foreign_key="workspace.id", index=True)
    user_id: uuid.UUID = Field(foreign_key="user.id", index=True)
    joined_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class WorkspaceMemberCreate(WorkspaceMemberBase):
    user_id: uuid.UUID


class WorkspaceMemberPublic(WorkspaceMemberBase):
    id: uuid.UUID
    workspace_id: uuid.UUID
    user_id: uuid.UUID
    joined_at: datetime


class WorkspaceMembersPublic(SQLModel):
    data: list[WorkspaceMemberPublic]
    count: int
