import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, Query, status
from sqlmodel import select

from app.api.deps import CurrentUserDep, RedisDep, SessionDep
from app.core.redis import invalidate_board_cache
from app.models.column import (
    WorkflowColumn,
    WorkflowColumnCreate,
    WorkflowColumnPublic,
    WorkflowColumnsPublic,
    WorkflowColumnUpdate,
)

router = APIRouter()


@router.post(
    "/", response_model=WorkflowColumnPublic, status_code=status.HTTP_201_CREATED
)
async def create_column(
    session: SessionDep,
    redis: RedisDep,
    column_in: WorkflowColumnCreate,
    current_user: CurrentUserDep,
) -> Any:
    """Create a new column in a project."""
    # Compute position if not provided
    if column_in.position is None:
        last_col = session.exec(
            select(WorkflowColumn)
            .where(WorkflowColumn.project_id == column_in.project_id)
            .order_by(WorkflowColumn.position.desc())  # type: ignore[attr-defined]
        ).first()
        position = (last_col.position + 1000.0) if last_col else 1000.0
    else:
        position = column_in.position

    column = WorkflowColumn(
        name=column_in.name,
        category=column_in.category,
        position=position,
        project_id=column_in.project_id,
        github_state=column_in.github_state,
    )
    session.add(column)
    session.commit()
    session.refresh(column)

    # Invalidate Redis board cache
    await invalidate_board_cache(redis, str(column.project_id))
    return column


@router.get("/", response_model=WorkflowColumnsPublic)
def read_columns(
    session: SessionDep,
    current_user: CurrentUserDep,
    project_id: uuid.UUID = Query(...),
) -> Any:
    """List columns for a project ordered by position."""
    statement = (
        select(WorkflowColumn)
        .where(WorkflowColumn.project_id == project_id)
        .order_by(WorkflowColumn.position)  # type: ignore[arg-type]
    )
    columns = session.exec(statement).all()
    return WorkflowColumnsPublic(
        data=[WorkflowColumnPublic.model_validate(c) for c in columns],
        count=len(columns),
    )


@router.patch("/{column_id}", response_model=WorkflowColumnPublic)
async def update_column(
    column_id: uuid.UUID,
    session: SessionDep,
    redis: RedisDep,
    column_in: WorkflowColumnUpdate,
    current_user: CurrentUserDep,
) -> Any:
    """Update column name, category, position, or GitHub mapping."""
    column = session.get(WorkflowColumn, column_id)
    if not column:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Column not found",
        )

    if column_in.name is not None:
        column.name = column_in.name
    if column_in.category is not None:
        column.category = column_in.category
    if column_in.position is not None:
        column.position = column_in.position
    if column_in.github_state is not None:
        column.github_state = column_in.github_state

    session.add(column)
    session.commit()
    session.refresh(column)

    await invalidate_board_cache(redis, str(column.project_id))
    return column


@router.delete("/{column_id}")
async def delete_column(
    column_id: uuid.UUID,
    session: SessionDep,
    redis: RedisDep,
    current_user: CurrentUserDep,
) -> dict[str, str]:
    """Delete a workflow column."""
    column = session.get(WorkflowColumn, column_id)
    if not column:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Column not found",
        )

    project_id = str(column.project_id)
    session.delete(column)
    session.commit()

    await invalidate_board_cache(redis, project_id)
    return {"message": "Column deleted successfully"}
