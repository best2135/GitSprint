import uuid
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from sqlmodel import Field, SQLModel


class Priority(StrEnum):
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

    @classmethod
    def _missing_(cls, value: object) -> Any:
        if isinstance(value, str):
            val_lower = value.lower()
            for member in cls:
                if member.value == val_lower or member.name.lower() == val_lower:
                    return member
        return None


# --- Issue Base & Table ---


class IssueBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None)
    priority: Priority = Field(default=Priority.NONE)
    story_points: int | None = Field(default=None, ge=0)
    position: float = Field(default=65535.0)
    column_id: uuid.UUID = Field(foreign_key="workflowcolumn.id", index=True)
    sprint_id: uuid.UUID | None = Field(
        default=None, foreign_key="sprint.id", index=True
    )
    epic_id: uuid.UUID | None = Field(default=None, foreign_key="epic.id", index=True)
    assignee_id: uuid.UUID | None = Field(
        default=None, foreign_key="user.id", index=True
    )


class Issue(IssueBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    identifier: str = Field(index=True)  # e.g., "SPRINT-42"
    project_id: uuid.UUID = Field(foreign_key="project.id", index=True)
    reporter_id: uuid.UUID = Field(foreign_key="user.id")

    # GitHub integration metadata
    github_issue_number: int | None = Field(default=None, index=True)
    github_issue_id: int | None = Field(default=None, index=True)
    github_html_url: str | None = Field(default=None)
    linked_branch_name: str | None = Field(default=None)

    closed_at: datetime | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class IssueCreate(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    priority: Priority = Priority.NONE
    story_points: int | None = Field(default=None, ge=0)
    project_id: uuid.UUID
    column_id: uuid.UUID
    sprint_id: uuid.UUID | None = None
    epic_id: uuid.UUID | None = None
    assignee_id: uuid.UUID | None = None
    linked_branch_name: str | None = None


class IssueUpdate(SQLModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    priority: Priority | None = None
    story_points: int | None = Field(default=None, ge=0)
    column_id: uuid.UUID | None = None
    sprint_id: uuid.UUID | None = None
    epic_id: uuid.UUID | None = None
    assignee_id: uuid.UUID | None = None
    linked_branch_name: str | None = None


class IssueMove(SQLModel):
    column_id: uuid.UUID
    position: float


class IssuePublic(IssueBase):
    id: uuid.UUID
    identifier: str
    project_id: uuid.UUID
    reporter_id: uuid.UUID
    github_issue_number: int | None
    github_html_url: str | None
    linked_branch_name: str | None
    closed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class IssuesPublic(SQLModel):
    data: list[IssuePublic]
    count: int


# --- Issue Subtask Checklist ---


class IssueSubtaskBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    completed: bool = Field(default=False)
    position: float = Field(default=1000.0)


class IssueSubtask(IssueSubtaskBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    issue_id: uuid.UUID = Field(foreign_key="issue.id", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class IssueSubtaskCreate(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    issue_id: uuid.UUID
    position: float | None = None


class IssueSubtaskUpdate(SQLModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    completed: bool | None = None
    position: float | None = None


class IssueSubtaskPublic(IssueSubtaskBase):
    id: uuid.UUID
    issue_id: uuid.UUID
    created_at: datetime


# --- Issue Discussion Comment ---


class IssueCommentBase(SQLModel):
    content: str = Field(min_length=1)


class IssueComment(IssueCommentBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    issue_id: uuid.UUID = Field(foreign_key="issue.id", index=True)
    author_id: uuid.UUID = Field(foreign_key="user.id", index=True)
    github_comment_id: int | None = Field(default=None, index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class IssueCommentCreate(SQLModel):
    content: str = Field(min_length=1)
    issue_id: uuid.UUID


class IssueCommentPublic(IssueCommentBase):
    id: uuid.UUID
    issue_id: uuid.UUID
    author_id: uuid.UUID
    github_comment_id: int | None
    created_at: datetime
