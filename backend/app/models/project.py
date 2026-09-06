import uuid
from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


class ProjectBase(SQLModel):
    name: str = Field(min_length=1, max_length=100)
    key: str = Field(min_length=2, max_length=10, index=True)  # e.g., "SPRINT"
    description: str | None = Field(default=None, max_length=500)
    workspace_id: uuid.UUID = Field(foreign_key="workspace.id", index=True)

    # GitHub Integration
    repo_owner: str | None = Field(default=None, max_length=100)
    repo_name: str | None = Field(default=None, max_length=100)
    github_repo_id: int | None = Field(default=None, index=True)


class Project(ProjectBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    webhook_secret: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ProjectCreate(SQLModel):
    name: str = Field(min_length=1, max_length=100)
    key: str = Field(min_length=2, max_length=10)
    description: str | None = Field(default=None, max_length=500)
    workspace_id: uuid.UUID
    repo_owner: str | None = None
    repo_name: str | None = None


class ProjectUpdate(SQLModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None
    repo_owner: str | None = None
    repo_name: str | None = None


class ProjectPublic(ProjectBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class ProjectsPublic(SQLModel):
    data: list[ProjectPublic]
    count: int
