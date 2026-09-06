from typing import Any

from fastapi import APIRouter, Header, HTTPException, Request, status

from app.core.config import settings
from app.core.rate_limit import limiter
from app.core.security import verify_github_signature
from app.tasks.webhook_worker import process_github_webhook

router = APIRouter()


@router.post("/github", status_code=status.HTTP_202_ACCEPTED)
@limiter.limit("300/minute")
async def github_webhook_endpoint(
    request: Request,
    x_github_event: str = Header(
        ..., description="GitHub event type (e.g., pull_request, issues)"
    ),
    x_hub_signature_256: str | None = Header(
        None, description="HMAC SHA-256 signature"
    ),
) -> dict[str, str]:
    """
    Ingest GitHub Webhook events with constant-time HMAC SHA-256 signature validation.
    Acknowledge payload immediately with HTTP 202 and offload processing to Celery task queue.
    """
    payload_bytes = await request.body()

    # If webhook secret is configured on the server, strictly require and verify HMAC signature
    if settings.GITHUB_WEBHOOK_SECRET and not verify_github_signature(
        payload=payload_bytes,
        signature_header=x_hub_signature_256,
        secret=settings.GITHUB_WEBHOOK_SECRET,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Hub-Signature-256 signature",
        )

    payload_json: dict[str, Any] = await request.json()

    # Offload to Celery worker asynchronously
    process_github_webhook.delay(event_type=x_github_event, payload=payload_json)

    return {"status": "accepted"}
