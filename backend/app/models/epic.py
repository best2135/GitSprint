import uuid
from datetime import UTC, datetime
from enum import StrEnum

from sqlmodel import Field, SQLModel


class EpicStatus(StrEnum):
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class EpicBase(SQLModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=1000)
    color: str = Field(default="#6366f1", max_length=20)  # Hex color code
    status: EpicStatus = Field(default=EpicStatus.PLANNED)
    project_id: uuid.UUID = Field(foreign_key="project.id", index=True)


class Epic(EpicBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class EpicCreate(SQLModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None
    color: str = "#6366f1"
    project_id: uuid.UUID


class EpicUpdate(SQLModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None
    color: str | None = None
    status: EpicStatus | None = None


class EpicPublic(EpicBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class EpicsPublic(SQLModel):
    data: list[EpicPublic]
    count: int
