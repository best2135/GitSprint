import uuid
from datetime import UTC, datetime

from sqlmodel import Field, SQLModel

# --- Git Commit Models ---


class GitCommitBase(SQLModel):
    sha: str = Field(index=True, max_length=40)
    message: str
    author_name: str
    author_email: str
    author_avatar_url: str | None = None
    committed_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC), index=True
    )
    additions: int = Field(default=0)
    deletions: int = Field(default=0)
    total_changes: int = Field(default=0)
    files_changed_count: int = Field(default=0)
    conventional_type: str | None = Field(default=None, index=True)
    conventional_scope: str | None = Field(default=None, index=True)
    html_url: str = Field(default="")


class GitCommit(GitCommitBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    project_id: uuid.UUID = Field(foreign_key="project.id", index=True)
    feature_id: uuid.UUID | None = Field(
        default=None, foreign_key="projectfeature.id", index=True
    )
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class GitCommitPublic(GitCommitBase):
    id: uuid.UUID
    project_id: uuid.UUID
    feature_id: uuid.UUID | None = None
    created_at: datetime


class GitCommitsPublic(SQLModel):
    data: list[GitCommitPublic]
    count: int


# --- Commit File Change (Hotspots) ---


class CommitFileChangeBase(SQLModel):
    filename: str = Field(index=True, max_length=512)
    status: str = Field(default="modified", max_length=32)
    additions: int = Field(default=0)
    deletions: int = Field(default=0)
    changes: int = Field(default=0)


class CommitFileChange(CommitFileChangeBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    commit_id: uuid.UUID = Field(foreign_key="gitcommit.id", index=True)
    project_id: uuid.UUID = Field(foreign_key="project.id", index=True)


class CommitFileChangePublic(CommitFileChangeBase):
    id: uuid.UUID
    commit_id: uuid.UUID
    project_id: uuid.UUID


# --- Project Feature Models ---


class ProjectFeatureBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    category: str = Field(
        default="Feature", max_length=64
    )  # Feature, Bugfix, Performance, Infrastructure, Docs
    scope: str | None = Field(default=None, max_length=64)
    description: str | None = None
    status: str = Field(default="shipped", max_length=32)  # shipped, in_progress
    first_commit_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    last_commit_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    total_commits: int = Field(default=1)
    total_additions: int = Field(default=0)
    total_deletions: int = Field(default=0)
    contributors_json: str = Field(default="[]")


class ProjectFeature(ProjectFeatureBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    project_id: uuid.UUID = Field(foreign_key="project.id", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ProjectFeaturePublic(ProjectFeatureBase):
    id: uuid.UUID
    project_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    commits: list[GitCommitPublic] = []


class ProjectFeaturesPublic(SQLModel):
    data: list[ProjectFeaturePublic]
    count: int


# --- Analytics & Intelligence Response Schemas ---


class CommitVelocityPoint(SQLModel):
    date: str
    commits: int
    additions: int
    deletions: int


class CodeHotspot(SQLModel):
    filename: str
    changes_count: int
    additions: int
    deletions: int


class ContributorStat(SQLModel):
    name: str
    email: str
    avatar_url: str | None = None
    commits_count: int
    additions: int
    deletions: int
    first_seen: str
    last_seen: str


class RepoInsightsSummary(SQLModel):
    total_commits: int
    total_features: int
    total_additions: int
    total_deletions: int
    active_contributors_count: int
    velocity: list[CommitVelocityPoint]
    hotspots: list[CodeHotspot]
    contributors: list[ContributorStat]
