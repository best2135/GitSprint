import hashlib
import hmac
import json
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.core.config import settings


def test_webhook_endpoint_success_with_valid_hmac(client: TestClient) -> None:
    secret = "test-webhook-signing-secret"
    original_secret = settings.GITHUB_WEBHOOK_SECRET
    settings.GITHUB_WEBHOOK_SECRET = secret

    payload = {
        "action": "opened",
        "repository": {"id": 12345, "name": "GitSprint"},
    }
    payload_bytes = json.dumps(payload).encode("utf-8")

    # Generate valid HMAC SHA-256 signature
    signature = hmac.new(
        secret.encode("utf-8"), msg=payload_bytes, digestmod=hashlib.sha256
    ).hexdigest()

    try:
        with patch(
            "app.tasks.webhook_worker.process_github_webhook.delay"
        ) as mock_celery:
            response = client.post(
                f"{settings.API_V1_STR}/webhooks/github",
                content=payload_bytes,
                headers={
                    "Content-Type": "application/json",
                    "X-GitHub-Event": "pull_request",
                    "X-Hub-Signature-256": f"sha256={signature}",
                },
            )
            assert response.status_code == 202
            assert response.json() == {"status": "accepted"}
            mock_celery.assert_called_once_with(
                event_type="pull_request", payload=payload
            )
    finally:
        settings.GITHUB_WEBHOOK_SECRET = original_secret


def test_webhook_endpoint_rejects_invalid_hmac(client: TestClient) -> None:
    secret = "test-webhook-signing-secret"
    original_secret = settings.GITHUB_WEBHOOK_SECRET
    settings.GITHUB_WEBHOOK_SECRET = secret

    payload = {"action": "opened"}
    payload_bytes = json.dumps(payload).encode("utf-8")

    try:
        response = client.post(
            f"{settings.API_V1_STR}/webhooks/github",
            content=payload_bytes,
            headers={
                "Content-Type": "application/json",
                "X-GitHub-Event": "pull_request",
                "X-Hub-Signature-256": "sha256=invalidhexsignature1234567890",
            },
        )
        assert response.status_code == 401
        assert "Invalid or missing" in response.json()["detail"]
    finally:
        settings.GITHUB_WEBHOOK_SECRET = original_secret
