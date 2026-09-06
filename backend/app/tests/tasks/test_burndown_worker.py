import uuid
from unittest.mock import patch

from sqlmodel import Session, select

from app.models.column import ColumnCategory, WorkflowColumn
from app.models.issue import Issue
from app.models.project import Project
from app.models.sprint import Sprint, SprintSnapshot, SprintStatus
from app.models.workspace import Workspace
from app.tasks.burndown_worker import snapshot_active_sprints


def test_snapshot_active_sprints_calculation(session: Session) -> None:
    # 1. Workspace & Project
    ws = Workspace(name="Burndown WS", slug="burndown-ws")
    session.add(ws)
    session.commit()

    project = Project(
        name="Burndown Project",
        key="BURN",
        workspace_id=ws.id,
    )
    session.add(project)
    session.commit()

    # 2. Columns: Todo, Done
    todo_col = WorkflowColumn(
        name="Todo",
        category=ColumnCategory.UNSTARTED,
        position=1000.0,
        project_id=project.id,
    )
    done_col = WorkflowColumn(
        name="Done",
        category=ColumnCategory.COMPLETED,
        position=2000.0,
        project_id=project.id,
    )
    session.add(todo_col)
    session.add(done_col)
    session.commit()

    # 3. Active Sprint
    sprint = Sprint(
        name="Sprint Active",
        status=SprintStatus.ACTIVE,
        project_id=project.id,
    )
    session.add(sprint)
    session.commit()

    # 4. Issues: one in Todo (5 pts), one in Done (3 pts)
    reporter_id = uuid.uuid4()
    issue1 = Issue(
        title="Todo issue",
        identifier="BURN-1",
        project_id=project.id,
        column_id=todo_col.id,
        sprint_id=sprint.id,
        story_points=5,
        reporter_id=reporter_id,
    )
    issue2 = Issue(
        title="Done issue",
        identifier="BURN-2",
        project_id=project.id,
        column_id=done_col.id,
        sprint_id=sprint.id,
        story_points=3,
        reporter_id=reporter_id,
    )
    session.add(issue1)
    session.add(issue2)
    session.commit()

    # 5. Run snapshot task
    with patch("app.tasks.burndown_worker.engine", session.bind):
        result = snapshot_active_sprints()

    assert result["status"] == "success"
    assert result["snapshots_created"] == 1

    session.refresh(sprint)
    assert sprint.completed_points == 3
    assert sprint.total_points == 8

    # 6. Verify SprintSnapshot created
    snapshot = session.exec(
        select(SprintSnapshot).where(SprintSnapshot.sprint_id == sprint.id)
    ).first()
    assert snapshot is not None
    assert snapshot.completed_points == 3
    assert snapshot.remaining_points == 5
