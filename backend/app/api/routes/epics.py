import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Query, status
from sqlmodel import func, select

from app.api.deps import CurrentUserDep, SessionDep
from app.models.epic import (
    Epic,
    EpicCreate,
    EpicPublic,
    EpicsPublic,
    EpicUpdate,
)

router = APIRouter()


@router.post("/", response_model=EpicPublic, status_code=status.HTTP_201_CREATED)
def create_epic(
    session: SessionDep,
    epic_in: EpicCreate,
    current_user: CurrentUserDep,
) -> Any:
    """Create a new epic initiative."""
    epic = Epic(
        name=epic_in.name,
        description=epic_in.description,
        color=epic_in.color,
        project_id=epic_in.project_id,
    )
    session.add(epic)
    session.commit()
    session.refresh(epic)
    return epic


@router.get("/", response_model=EpicsPublic)
def read_epics(
    session: SessionDep,
    current_user: CurrentUserDep,
    project_id: uuid.UUID = Query(...),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
) -> Any:
    """List epics in a project."""
    count_statement = (
        select(func.count()).select_from(Epic).where(Epic.project_id == project_id)
    )
    count = session.exec(count_statement).one()

    statement = (
        select(Epic)
        .where(Epic.project_id == project_id)
        .order_by(Epic.created_at.desc())  # type: ignore[attr-defined]
        .offset(skip)
        .limit(limit)
    )
    epics = session.exec(statement).all()

    return EpicsPublic(
        data=[EpicPublic.model_validate(e) for e in epics],
        count=count,
    )


@router.get("/{epic_id}", response_model=EpicPublic)
def get_epic(
    epic_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> Any:
    """Get single epic by ID."""
    epic = session.get(Epic, epic_id)
    if not epic:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Epic not found",
        )
    return epic


@router.patch("/{epic_id}", response_model=EpicPublic)
def update_epic(
    epic_id: uuid.UUID,
    session: SessionDep,
    epic_in: EpicUpdate,
    current_user: CurrentUserDep,
) -> Any:
    """Update epic name, description, color, or status."""
    epic = session.get(Epic, epic_id)
    if not epic:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Epic not found",
        )

    if epic_in.name is not None:
        epic.name = epic_in.name
    if epic_in.description is not None:
        epic.description = epic_in.description
    if epic_in.color is not None:
        epic.color = epic_in.color
    if epic_in.status is not None:
        epic.status = epic_in.status

    session.add(epic)
    session.commit()
    session.refresh(epic)
    return epic
