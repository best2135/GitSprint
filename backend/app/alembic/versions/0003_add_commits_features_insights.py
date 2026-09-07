"""Add commits, features, and file changes for repository intelligence

Revision ID: 0003_add_commits_features_insights
Revises: 0002_domain_models
Create Date: 2026-09-07 12:20:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0003_add_commits_features_insights"
down_revision: str | None = "0002_domain_models"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. Project Feature table
    op.create_table(
        "projectfeature",
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("scope", sa.String(length=64), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("first_commit_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_commit_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("total_commits", sa.Integer(), nullable=False, default=1),
        sa.Column("total_additions", sa.Integer(), nullable=False, default=0),
        sa.Column("total_deletions", sa.Integer(), nullable=False, default=0),
        sa.Column("contributors_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["project.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_projectfeature_project_id"),
        "projectfeature",
        ["project_id"],
        unique=False,
    )

    # 2. Git Commit table
    op.create_table(
        "gitcommit",
        sa.Column("sha", sa.String(length=40), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("author_name", sa.String(length=255), nullable=False),
        sa.Column("author_email", sa.String(length=255), nullable=False),
        sa.Column("author_avatar_url", sa.String(length=512), nullable=True),
        sa.Column("committed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("additions", sa.Integer(), nullable=False, default=0),
        sa.Column("deletions", sa.Integer(), nullable=False, default=0),
        sa.Column("total_changes", sa.Integer(), nullable=False, default=0),
        sa.Column("files_changed_count", sa.Integer(), nullable=False, default=0),
        sa.Column("conventional_type", sa.String(length=64), nullable=True),
        sa.Column("conventional_scope", sa.String(length=64), nullable=True),
        sa.Column("html_url", sa.String(length=512), nullable=False, default=""),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("feature_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["project.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["feature_id"], ["projectfeature.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_gitcommit_sha"), "gitcommit", ["sha"], unique=False)
    op.create_index(
        op.f("ix_gitcommit_project_id"), "gitcommit", ["project_id"], unique=False
    )
    op.create_index(
        op.f("ix_gitcommit_feature_id"), "gitcommit", ["feature_id"], unique=False
    )
    op.create_index(
        op.f("ix_gitcommit_committed_at"), "gitcommit", ["committed_at"], unique=False
    )
    op.create_index(
        op.f("ix_gitcommit_conventional_type"),
        "gitcommit",
        ["conventional_type"],
        unique=False,
    )
    op.create_index(
        op.f("ix_gitcommit_conventional_scope"),
        "gitcommit",
        ["conventional_scope"],
        unique=False,
    )

    # 3. Commit File Change table
    op.create_table(
        "commitfilechange",
        sa.Column("filename", sa.String(length=512), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, default="modified"),
        sa.Column("additions", sa.Integer(), nullable=False, default=0),
        sa.Column("deletions", sa.Integer(), nullable=False, default=0),
        sa.Column("changes", sa.Integer(), nullable=False, default=0),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("commit_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["commit_id"], ["gitcommit.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["project.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_commitfilechange_commit_id"),
        "commitfilechange",
        ["commit_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_commitfilechange_project_id"),
        "commitfilechange",
        ["project_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_commitfilechange_filename"),
        "commitfilechange",
        ["filename"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("commitfilechange")
    op.drop_table("gitcommit")
    op.drop_table("projectfeature")
