from sqlmodel import SQLModel

from app.models.column import WorkflowColumnPublic
from app.models.issue import IssuePublic
from app.models.project import ProjectPublic
from app.models.sprint import SprintPublic


class BoardColumnWithIssues(SQLModel):
    column: WorkflowColumnPublic
    issues: list[IssuePublic]


class BoardPublic(SQLModel):
    project: ProjectPublic
    columns: list[BoardColumnWithIssues]
    active_sprint: SprintPublic | None = None
