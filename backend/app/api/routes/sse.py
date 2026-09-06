import asyncio
import json
from typing import Any

from fastapi import APIRouter, Query, Request
from sse_starlette.sse import EventSourceResponse

from app.core.config import settings
from app.core.redis import get_redis_client

router = APIRouter()


@router.get("/subscribe")
async def subscribe_project_events(
    request: Request,
    project_id: str = Query(..., description="Project UUID to subscribe to"),
) -> EventSourceResponse:
    """Subscribe to real-time project events streamed via Server-Sent Events (SSE)."""
    channel_name = f"gitsprint:events:{project_id}"

    async def event_generator() -> Any:
        redis = await get_redis_client()
        pubsub = redis.pubsub()
        await pubsub.subscribe(channel_name)
        try:
            # Yield initial connection ping
            yield {
                "event": "connected",
                "data": json.dumps({"status": "connected", "project_id": project_id}),
            }
            while True:
                message = await pubsub.get_message(
                    ignore_subscribe_messages=True, timeout=1.0
                )
                if message and message.get("data"):
                    raw_data = message["data"]
                    if isinstance(raw_data, bytes):
                        raw_data = raw_data.decode("utf-8")
                    yield {
                        "event": "board_update",
                        "data": raw_data,
                    }
                    if settings.ENVIRONMENT == "test":
                        break
                await asyncio.sleep(0.05)
        finally:
            try:
                await pubsub.unsubscribe(channel_name)
                await pubsub.close()
                await redis.close()
            except Exception:
                pass

    ping_interval = 0 if settings.ENVIRONMENT == "test" else 15
    return EventSourceResponse(event_generator(), ping=ping_interval)
