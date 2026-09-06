import json
import uuid
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_sse_subscribe_stream() -> None:
    project_id = str(uuid.uuid4())

    mock_pubsub = AsyncMock()
    mock_pubsub.subscribe = AsyncMock()
    mock_pubsub.unsubscribe = AsyncMock()
    mock_pubsub.close = AsyncMock()

    sent_message = False

    async def fake_get_message(*args: Any, **kwargs: Any) -> dict[str, Any] | None:
        nonlocal sent_message
        if not sent_message:
            sent_message = True
            return {
                "type": "message",
                "data": json.dumps(
                    {"event": "board_update", "data": {"issue_id": "123"}}
                ),
            }
        return None

    mock_pubsub.get_message = fake_get_message

    mock_redis = AsyncMock()
    mock_redis.pubsub = MagicMock(return_value=mock_pubsub)
    mock_redis.close = AsyncMock()

    with patch("app.api.routes.sse.get_redis_client", return_value=mock_redis):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            async with client.stream(
                "GET", f"/api/v1/sse/subscribe?project_id={project_id}"
            ) as response:
                assert response.status_code == 200
                assert "text/event-stream" in response.headers["content-type"]

                lines = []
                async for line in response.aiter_lines():
                    lines.append(line)

                content = "\n".join(lines)
                assert "event: connected" in content
                assert "event: board_update" in content
                assert "123" in content
