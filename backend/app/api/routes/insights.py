import contextlib
import json
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, status
from sqlmodel import col, func, select

from app.api.deps import CurrentUserDep, RedisDep, SessionDep
from app.models.commit import (
    CodeHotspot,
    CommitFileChange,
    CommitVelocityPoint,
    ContributorStat,
    GitCommit,
    ProjectFeature,
    RepoInsightsSummary,
)
from app.models.project import Project
from app.models.workspace import WorkspaceMember

router = APIRouter()

INSIGHTS_CACHE_KEY = "gitsprint:cache:project:{project_id}:insights"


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


@router.get("/{project_id}/insights", response_model=RepoInsightsSummary)
async def get_project_insights(
    project_id: uuid.UUID,
    session: SessionDep,
    redis: RedisDep,
    current_user: CurrentUserDep,
) -> Any:
    """
    Get aggregated repository intelligence and engineering metrics
    with cache-aside optimization.
    """
    _verify_project_access(session, project_id, current_user)

    cache_key = INSIGHTS_CACHE_KEY.format(project_id=str(project_id))
    with contextlib.suppress(Exception):
        cached = await redis.get(cache_key)
        if cached:
            return RepoInsightsSummary.model_validate(json.loads(cached))

    # High-level counters
    total_commits = (
        session.exec(
            select(func.count())
            .select_from(GitCommit)
            .where(GitCommit.project_id == project_id)
        ).one()
        or 0
    )

    total_features = (
        session.exec(
            select(func.count())
            .select_from(ProjectFeature)
            .where(ProjectFeature.project_id == project_id)
        ).one()
        or 0
    )

    total_additions = (
        session.exec(
            select(func.coalesce(func.sum(GitCommit.additions), 0)).where(
                GitCommit.project_id == project_id
            )
        ).one()
        or 0
    )

    total_deletions = (
        session.exec(
            select(func.coalesce(func.sum(GitCommit.deletions), 0)).where(
                GitCommit.project_id == project_id
            )
        ).one()
        or 0
    )

    # Fetch commits for velocity and contributor stats
    commits = session.exec(
        select(GitCommit)
        .where(GitCommit.project_id == project_id)
        .order_by(col(GitCommit.committed_at).asc())
    ).all()

    # Aggregate Velocity
    daily_stats: dict[str, dict[str, int]] = {}
    contrib_map: dict[str, dict[str, Any]] = {}

    for c in commits:
        day_str = c.committed_at.strftime("%Y-%m-%d")
        if day_str not in daily_stats:
            daily_stats[day_str] = {"commits": 0, "additions": 0, "deletions": 0}
        daily_stats[day_str]["commits"] += 1
        daily_stats[day_str]["additions"] += c.additions
        daily_stats[day_str]["deletions"] += c.deletions

        # Contributor aggregation
        email = c.author_email or "unknown@github.com"
        if email not in contrib_map:
            contrib_map[email] = {
                "name": c.author_name or "Unknown",
                "email": email,
                "avatar_url": c.author_avatar_url,
                "commits_count": 0,
                "additions": 0,
                "deletions": 0,
                "first_seen": c.committed_at,
                "last_seen": c.committed_at,
            }
        contrib_map[email]["commits_count"] += 1
        contrib_map[email]["additions"] += c.additions
        contrib_map[email]["deletions"] += c.deletions
        if c.author_avatar_url and not contrib_map[email]["avatar_url"]:
            contrib_map[email]["avatar_url"] = c.author_avatar_url
        if c.committed_at < contrib_map[email]["first_seen"]:
            contrib_map[email]["first_seen"] = c.committed_at
        if c.committed_at > contrib_map[email]["last_seen"]:
            contrib_map[email]["last_seen"] = c.committed_at

    velocity = [
        CommitVelocityPoint(
            date=d,
            commits=data["commits"],
            additions=data["additions"],
            deletions=data["deletions"],
        )
        for d, data in sorted(daily_stats.items())
    ]

    contributors = [
        ContributorStat(
            name=data["name"],
            email=data["email"],
            avatar_url=data["avatar_url"],
            commits_count=data["commits_count"],
            additions=data["additions"],
            deletions=data["deletions"],
            first_seen=data["first_seen"].strftime("%Y-%m-%d"),
            last_seen=data["last_seen"].strftime("%Y-%m-%d"),
        )
        for data in sorted(
            contrib_map.values(), key=lambda x: int(x["commits_count"]), reverse=True
        )
    ]

    # Hotspots analysis from CommitFileChange
    file_changes = session.exec(
        select(CommitFileChange).where(CommitFileChange.project_id == project_id)
    ).all()

    files_map: dict[str, dict[str, int]] = {}
    for fc in file_changes:
        if fc.filename not in files_map:
            files_map[fc.filename] = {"count": 0, "additions": 0, "deletions": 0}
        files_map[fc.filename]["count"] += 1
        files_map[fc.filename]["additions"] += fc.additions
        files_map[fc.filename]["deletions"] += fc.deletions

    sorted_files = sorted(
        files_map.items(),
        key=lambda item: (item[1]["count"], item[1]["additions"]),
        reverse=True,
    )[:15]

    hotspots = [
        CodeHotspot(
            filename=fname,
            changes_count=data["count"],
            additions=data["additions"],
            deletions=data["deletions"],
        )
        for fname, data in sorted_files
    ]

    summary = RepoInsightsSummary(
        total_commits=total_commits,
        total_features=total_features,
        total_additions=int(total_additions),
        total_deletions=int(total_deletions),
        active_contributors_count=len(contributors),
        velocity=velocity,
        hotspots=hotspots,
        contributors=contributors,
    )

    with contextlib.suppress(Exception):
        await redis.set(cache_key, summary.model_dump_json(), ex=600)

    return summary
