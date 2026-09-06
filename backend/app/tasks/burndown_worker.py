from datetime import UTC, datetime
from typing import Any

from sqlmodel import Session, select

from app.core.db import engine
from app.models.column import ColumnCategory, WorkflowColumn
from app.models.issue import Issue
from app.models.sprint import Sprint, SprintSnapshot, SprintStatus
from app.tasks.celery_app import celery_app


@celery_app.task(name="app.tasks.burndown_worker.snapshot_active_sprints")
def snapshot_active_sprints() -> dict[str, Any]:
    """
    Periodic Celery Beat task:
    Takes an hourly snapshot of all active sprints for burndown calculations.
    """
    now = datetime.now(UTC)
    snapshotted_count = 0

    with Session(engine) as session:
        active_sprints = session.exec(
            select(Sprint).where(Sprint.status == SprintStatus.ACTIVE)
        ).all()

        for sprint in active_sprints:
            # Fetch all columns for the sprint's project
            columns = session.exec(
                select(WorkflowColumn).where(
                    WorkflowColumn.project_id == sprint.project_id
                )
            ).all()

            completed_column_ids = {
                c.id for c in columns if c.category == ColumnCategory.COMPLETED
            }

            # Fetch all issues in this sprint
            issues = session.exec(
                select(Issue).where(Issue.sprint_id == sprint.id)
            ).all()

            completed_pts = sum(
                i.story_points or 0
                for i in issues
                if i.column_id in completed_column_ids
            )
            remaining_pts = sum(
                i.story_points or 0
                for i in issues
                if i.column_id not in completed_column_ids
            )

            # Update live totals on the Sprint
            sprint.completed_points = completed_pts
            sprint.total_points = completed_pts + remaining_pts
            session.add(sprint)

            # Record immutable historical snapshot
            snapshot = SprintSnapshot(
                sprint_id=sprint.id,
                remaining_points=remaining_pts,
                completed_points=completed_pts,
                snapshot_at=now,
            )
            session.add(snapshot)
            snapshotted_count += 1

        session.commit()

    return {
        "status": "success",
        "snapshots_created": snapshotted_count,
        "timestamp": now.isoformat(),
    }
