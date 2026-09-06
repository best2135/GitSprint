"""Domain models for GitSprint

Revision ID: 0002_domain_models
Revises: 0001_initial_user_table
Create Date: 2026-09-07 02:55:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002_domain_models"
down_revision: str | None = "0001_initial_user_table"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. Workspace table
    op.create_table(
        "workspace",
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_workspace_slug"), "workspace", ["slug"], unique=True)

    # 2. WorkspaceMember table
    op.create_table(
        "workspacemember",
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"]),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspace.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_workspacemember_user_id"), "workspacemember", ["user_id"], unique=False
    )
    op.create_index(
        op.f("ix_workspacemember_workspace_id"),
        "workspacemember",
        ["workspace_id"],
        unique=False,
    )

    # 3. Project table
    op.create_table(
        "project",
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("key", sa.String(length=10), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("repo_owner", sa.String(length=100), nullable=True),
        sa.Column("repo_name", sa.String(length=100), nullable=True),
        sa.Column("github_repo_id", sa.Integer(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("webhook_secret", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspace.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_project_key"), "project", ["key"], unique=False)
    op.create_index(
        op.f("ix_project_workspace_id"), "project", ["workspace_id"], unique=False
    )
    op.create_index(
        op.f("ix_project_github_repo_id"), "project", ["github_repo_id"], unique=False
    )

    # 4. WorkflowColumn table
    op.create_table(
        "workflowcolumn",
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("category", sa.String(length=30), nullable=False),
        sa.Column("position", sa.Float(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("github_state", sa.String(length=20), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["project.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_workflowcolumn_project_id"),
        "workflowcolumn",
        ["project_id"],
        unique=False,
    )

    # 5. Sprint table
    op.create_table(
        "sprint",
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("goal", sa.String(length=500), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("start_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("end_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("total_points", sa.Integer(), nullable=False),
        sa.Column("completed_points", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["project.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_sprint_project_id"), "sprint", ["project_id"], unique=False
    )

    # 6. SprintSnapshot table
    op.create_table(
        "sprintsnapshot",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("sprint_id", sa.Uuid(), nullable=False),
        sa.Column("remaining_points", sa.Integer(), nullable=False),
        sa.Column("completed_points", sa.Integer(), nullable=False),
        sa.Column("snapshot_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["sprint_id"], ["sprint.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_sprintsnapshot_sprint_id"),
        "sprintsnapshot",
        ["sprint_id"],
        unique=False,
    )

    # 7. Epic table
    op.create_table(
        "epic",
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=1000), nullable=True),
        sa.Column("color", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["project.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_epic_project_id"), "epic", ["project_id"], unique=False)

    # 8. Issue table
    op.create_table(
        "issue",
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.String(), nullable=True),
        sa.Column("priority", sa.String(length=20), nullable=False),
        sa.Column("story_points", sa.Integer(), nullable=True),
        sa.Column("position", sa.Float(), nullable=False),
        sa.Column("column_id", sa.Uuid(), nullable=False),
        sa.Column("sprint_id", sa.Uuid(), nullable=True),
        sa.Column("epic_id", sa.Uuid(), nullable=True),
        sa.Column("assignee_id", sa.Uuid(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("identifier", sa.String(length=50), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("reporter_id", sa.Uuid(), nullable=False),
        sa.Column("github_issue_number", sa.Integer(), nullable=True),
        sa.Column("github_issue_id", sa.Integer(), nullable=True),
        sa.Column("github_html_url", sa.String(), nullable=True),
        sa.Column("linked_branch_name", sa.String(), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["assignee_id"], ["user.id"]),
        sa.ForeignKeyConstraint(["column_id"], ["workflowcolumn.id"]),
        sa.ForeignKeyConstraint(["epic_id"], ["epic.id"]),
        sa.ForeignKeyConstraint(["project_id"], ["project.id"]),
        sa.ForeignKeyConstraint(["reporter_id"], ["user.id"]),
        sa.ForeignKeyConstraint(["sprint_id"], ["sprint.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_issue_column_id"), "issue", ["column_id"], unique=False)
    op.create_index(op.f("ix_issue_project_id"), "issue", ["project_id"], unique=False)
    op.create_index(op.f("ix_issue_identifier"), "issue", ["identifier"], unique=False)
    op.create_index(op.f("ix_issue_sprint_id"), "issue", ["sprint_id"], unique=False)
    op.create_index(op.f("ix_issue_epic_id"), "issue", ["epic_id"], unique=False)
    op.create_index(
        op.f("ix_issue_assignee_id"), "issue", ["assignee_id"], unique=False
    )
    op.create_index(
        op.f("ix_issue_github_issue_number"),
        "issue",
        ["github_issue_number"],
        unique=False,
    )

    # 9. IssueSubtask table
    op.create_table(
        "issuesubtask",
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("completed", sa.Boolean(), nullable=False),
        sa.Column("position", sa.Float(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("issue_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["issue_id"], ["issue.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_issuesubtask_issue_id"), "issuesubtask", ["issue_id"], unique=False
    )

    # 10. IssueComment table
    op.create_table(
        "issuecomment",
        sa.Column("content", sa.String(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("issue_id", sa.Uuid(), nullable=False),
        sa.Column("author_id", sa.Uuid(), nullable=False),
        sa.Column("github_comment_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["author_id"], ["user.id"]),
        sa.ForeignKeyConstraint(["issue_id"], ["issue.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_issuecomment_issue_id"), "issuecomment", ["issue_id"], unique=False
    )
    op.create_index(
        op.f("ix_issuecomment_author_id"), "issuecomment", ["author_id"], unique=False
    )


def downgrade() -> None:
    op.drop_table("issuecomment")
    op.drop_table("issuesubtask")
    op.drop_table("issue")
    op.drop_table("epic")
    op.drop_table("sprintsnapshot")
    op.drop_table("sprint")
    op.drop_table("workflowcolumn")
    op.drop_table("project")
    op.drop_table("workspacemember")
    op.drop_table("workspace")
