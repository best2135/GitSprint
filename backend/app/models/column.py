import uuid
from datetime import UTC, datetime
from enum import StrEnum

from sqlmodel import Field, SQLModel


class ColumnCategory(StrEnum):
    BACKLOG = "backlog"
    UNSTARTED = "unstarted"
    STARTED = "started"
    IN_REVIEW = "in_review"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class GitHubMappedState(StrEnum):
    OPEN = "open"
    CLOSED = "closed"
    NONE = "none"


class WorkflowColumnBase(SQLModel):
    name: str = Field(min_length=1, max_length=50)
    category: ColumnCategory = Field(default=ColumnCategory.UNSTARTED)
    position: float = Field(default=1000.0)
    project_id: uuid.UUID = Field(foreign_key="project.id", index=True)
    github_state: GitHubMappedState = Field(default=GitHubMappedState.NONE)


class WorkflowColumn(WorkflowColumnBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class WorkflowColumnCreate(SQLModel):
    name: str = Field(min_length=1, max_length=50)
    category: ColumnCategory = Field(default=ColumnCategory.UNSTARTED)
    position: float | None = None
    project_id: uuid.UUID
    github_state: GitHubMappedState = Field(default=GitHubMappedState.NONE)


class WorkflowColumnUpdate(SQLModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    category: ColumnCategory | None = None
    position: float | None = None
    github_state: GitHubMappedState | None = None


class WorkflowColumnPublic(WorkflowColumnBase):
    id: uuid.UUID
    created_at: datetime


class WorkflowColumnsPublic(SQLModel):
    data: list[WorkflowColumnPublic]
    count: int
