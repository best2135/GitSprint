import contextlib
import json
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, status
from sqlmodel import col, select

from app.api.deps import CurrentUserDep, RedisDep, SessionDep
from app.models.commit import (
    GitCommit,
    GitCommitPublic,
    ProjectFeature,
    ProjectFeaturePublic,
    ProjectFeaturesPublic,
)
from app.models.project import Project
from app.models.workspace import WorkspaceMember

router = APIRouter()

FEATURES_CACHE_KEY = "gitsprint:cache:project:{project_id}:features"


def _verify_project_access(
    session: SessionDep, project_id: uuid.UUID, current_user: CurrentUserDep
) -> Project:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    member = session.exec(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == project.workspace_id,
            WorkspaceMember.user_id == current_user.id,
        )
    ).first()
    if not member and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this workspace",
        )
    return project


@router.get("/{project_id}/features", response_model=ProjectFeaturesPublic)
async def get_project_features(
    project_id: uuid.UUID,
    session: SessionDep,
    redis: RedisDep,
    current_user: CurrentUserDep,
) -> Any:
    """List detected features clustered from project commits with cache-aside pattern."""
    _verify_project_access(session, project_id, current_user)

    cache_key = FEATURES_CACHE_KEY.format(project_id=str(project_id))
    with contextlib.suppress(Exception):
        cached = await redis.get(cache_key)
        if cached:
            return ProjectFeaturesPublic.model_validate(json.loads(cached))

    features = session.exec(
        select(ProjectFeature)
        .where(ProjectFeature.project_id == project_id)
        .order_by(col(ProjectFeature.last_commit_at).desc())
    ).all()

    features_public: list[ProjectFeaturePublic] = []
    for f in features:
        commits = session.exec(
            select(GitCommit)
            .where(GitCommit.feature_id == f.id)
            .order_by(col(GitCommit.committed_at).desc())
            .limit(10)
        ).all()
        f_pub = ProjectFeaturePublic.model_validate(f)
        f_pub.commits = [GitCommitPublic.model_validate(c) for c in commits]
        features_public.append(f_pub)

    result = ProjectFeaturesPublic(
        data=features_public,
        count=len(features_public),
    )

    with contextlib.suppress(Exception):
        await redis.set(cache_key, result.model_dump_json(), ex=1800)

    return result


@router.get(
    "/{project_id}/features/{feature_id}",
    response_model=ProjectFeaturePublic,
)
def get_project_feature_detail(
    project_id: uuid.UUID,
    feature_id: uuid.UUID,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> Any:
    """Get single feature detail including all associated commits."""
    _verify_project_access(session, project_id, current_user)

    feature = session.exec(
        select(ProjectFeature).where(
            ProjectFeature.id == feature_id,
            ProjectFeature.project_id == project_id,
        )
    ).first()

    if not feature:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feature not found",
        )

    commits = session.exec(
        select(GitCommit)
        .where(GitCommit.feature_id == feature.id)
        .order_by(col(GitCommit.committed_at).desc())
    ).all()

    feature_pub = ProjectFeaturePublic.model_validate(feature)
    feature_pub.commits = [GitCommitPublic.model_validate(c) for c in commits]
    return feature_pub
