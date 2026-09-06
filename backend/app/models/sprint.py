import uuid
from datetime import UTC, datetime
from enum import StrEnum

from sqlmodel import Field, SQLModel


class SprintStatus(StrEnum):
    PLANNING = "planning"
    ACTIVE = "active"
    COMPLETED = "completed"


class SprintBase(SQLModel):
    name: str = Field(min_length=1, max_length=100)
    goal: str | None = Field(default=None, max_length=500)
    status: SprintStatus = Field(default=SprintStatus.PLANNING)
    start_date: datetime | None = None
    end_date: datetime | None = None
    project_id: uuid.UUID = Field(foreign_key="project.id", index=True)


class Sprint(SprintBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    total_points: int = Field(default=0)
    completed_points: int = Field(default=0)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class SprintCreate(SQLModel):
    name: str = Field(min_length=1, max_length=100)
    goal: str | None = None
    project_id: uuid.UUID
    start_date: datetime | None = None
    end_date: datetime | None = None


class SprintUpdate(SQLModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    goal: str | None = None
    status: SprintStatus | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None


class SprintPublic(SprintBase):
    id: uuid.UUID
    total_points: int
    completed_points: int
    created_at: datetime
    updated_at: datetime


class SprintsPublic(SQLModel):
    data: list[SprintPublic]
    count: int


# --- Sprint Snapshot for Burndown History ---


class SprintSnapshot(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    sprint_id: uuid.UUID = Field(foreign_key="sprint.id", index=True)
    remaining_points: int = Field(default=0)
    completed_points: int = Field(default=0)
    snapshot_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class SprintSnapshotPublic(SQLModel):
    id: uuid.UUID
    sprint_id: uuid.UUID
    remaining_points: int
    completed_points: int
    snapshot_at: datetime
