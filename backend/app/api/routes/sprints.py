import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Query, status
from sqlmodel import func, select

from app.api.deps import CurrentUserDep, SessionDep
from app.models.sprint import (
    Sprint,
    SprintCreate,
    SprintPublic,
    SprintSnapshot,
    SprintSnapshotPublic,
    SprintsPublic,
    SprintStatus,
    SprintUpdate,
)

router = APIRouter()


@router.post("/", response_model=SprintPublic, status_code=status.HTTP_201_CREATED)
def create_sprint(
    session: SessionDep,
    sprint_in: SprintCreate,
    current_user: CurrentUserDep,
) -> Any:
    """Create a new sprint in planning mode."""
    sprint = Sprint(
        name=sprint_in.name,
        goal=sprint_in.goal,
        project_id=sprint_in.project_id,
        start_date=sprint_in.start_date,
        end_date=sprint_in.end_date,
        status=SprintStatus.PLANNING,
    )
    session.add(sprint)
    session.commit()
    session.refresh(sprint)
    return sprint


@router.get("/", response_model=SprintsPublic)
def read_sprints(
    session: SessionDep,
    current_user: CurrentUserDep,
    project_id: uuid.UUID = Query(...),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
) -> Any:
    """List sprints for a project."""
    count_statement = (
        select(func.count()).select_from(Sprint).where(Sprint.project_id == project_id)
    )
    count = session.exec(count_statement).one()

    statement = (
        select(Sprint)
        .where(Sprint.project_id == project_id)
        .order_by(Sprint.created_at.desc())  # type: ignore[attr-defined]
        .offset(skip)
        .limit(limit)
    )
    sprints = session.exec(statement).all()

    return SprintsPublic(
        data=[SprintPublic.model_validate(s) for s in sprints],
        count=count,
    )


@router.get("/{sprint_id}", response_model=SprintPublic)
def get_sprint(
    sprint_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> Any:
    """Get sprint details."""
    sprint = session.get(Sprint, sprint_id)
    if not sprint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sprint not found",
        )
    return sprint


@router.patch("/{sprint_id}", response_model=SprintPublic)
def update_sprint(
    sprint_id: uuid.UUID,
    session: SessionDep,
    sprint_in: SprintUpdate,
    current_user: CurrentUserDep,
) -> Any:
    """Update sprint status, goal, or schedule."""
    sprint = session.get(Sprint, sprint_id)
    if not sprint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sprint not found",
        )

    if sprint_in.name is not None:
        sprint.name = sprint_in.name
    if sprint_in.goal is not None:
        sprint.goal = sprint_in.goal
    if sprint_in.start_date is not None:
        sprint.start_date = sprint_in.start_date
    if sprint_in.end_date is not None:
        sprint.end_date = sprint_in.end_date

    # If activating this sprint, ensure no other sprint is currently active for this project
    if sprint_in.status == SprintStatus.ACTIVE and sprint.status != SprintStatus.ACTIVE:
        active_sprint = session.exec(
            select(Sprint).where(
                Sprint.project_id == sprint.project_id,
                Sprint.status == SprintStatus.ACTIVE,
                Sprint.id != sprint.id,
            )
        ).first()
        if active_sprint:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Sprint '{active_sprint.name}' is already active for this project",
            )
        sprint.status = SprintStatus.ACTIVE
        if not sprint.start_date:
            sprint.start_date = datetime.now(UTC)
    elif sprint_in.status is not None:
        sprint.status = sprint_in.status

    session.add(sprint)
    session.commit()
    session.refresh(sprint)
    return sprint


@router.get("/{sprint_id}/burndown", response_model=list[SprintSnapshotPublic])
def get_sprint_burndown(
    sprint_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> Any:
    """Get historical burndown snapshot data points for a sprint."""
    statement = (
        select(SprintSnapshot)
        .where(SprintSnapshot.sprint_id == sprint_id)
        .order_by(SprintSnapshot.snapshot_at)  # type: ignore[arg-type]
    )
    snapshots = session.exec(statement).all()
    return snapshots
