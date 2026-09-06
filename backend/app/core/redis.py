from __future__ import annotations

import json
from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING, Any

import redis.asyncio as aioredis
from redis.asyncio import Redis

from app.core.config import settings

if TYPE_CHECKING:
    RedisClient = Redis[str]
else:
    RedisClient = Redis

BOARD_CACHE_KEY = "gitsprint:cache:board:{project_id}"
SPRINT_CACHE_KEY = "gitsprint:cache:sprint:{sprint_id}:burndown"


async def get_redis_client() -> RedisClient:
    return aioredis.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True,
    )


async def get_redis() -> AsyncGenerator[RedisClient, None]:
    client = await get_redis_client()
    try:
        yield client
    finally:
        await client.close()


# --- Cache-Aside Helpers ---


async def get_cached_board(
    redis: RedisClient, project_id: str
) -> dict[str, Any] | None:
    cached = await redis.get(BOARD_CACHE_KEY.format(project_id=project_id))
    if cached:
        return json.loads(cached)  # type: ignore[no-any-return]
    return None


async def set_cached_board(
    redis: RedisClient, project_id: str, data: dict[str, Any], ttl: int = 3600
) -> None:
    await redis.set(
        BOARD_CACHE_KEY.format(project_id=project_id),
        json.dumps(data),
        ex=ttl,
    )


async def invalidate_board_cache(redis: RedisClient, project_id: str) -> None:
    await redis.delete(BOARD_CACHE_KEY.format(project_id=project_id))


EVENT_CHANNEL_KEY = "gitsprint:events:{project_id}"


async def broadcast_board_event(
    redis: RedisClient,
    project_id: str,
    event_type: str = "board_update",
    data: dict[str, Any] | None = None,
) -> None:
    """Publish a real-time event for SSE subscribers and invalidate board cache."""
    await invalidate_board_cache(redis, project_id)
    try:
        channel = EVENT_CHANNEL_KEY.format(project_id=project_id)
        payload = json.dumps({"event": event_type, "data": data or {}})
        await redis.publish(channel, payload)
    except Exception:
        # Graceful fallback when Redis pub/sub is unavailable or in offline tests
        pass
