import hashlib
import hmac
from datetime import timedelta

from app.core.security import (
    create_access_token,
    decode_jwt_token,
    decrypt_token,
    encrypt_token,
    get_password_hash,
    verify_github_signature,
    verify_password,
)


def test_password_hashing() -> None:
    password = "SuperSecretPassword123!"
    hashed = get_password_hash(password)
    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("WrongPassword!", hashed) is False


def test_jwt_access_token() -> None:
    subject = "12345678-1234-5678-1234-567812345678"
    token = create_access_token(subject=subject, expires_delta=timedelta(minutes=15))
    assert isinstance(token, str)

    decoded_sub = decode_jwt_token(token)
    assert decoded_sub == subject


def test_jwt_expired_token() -> None:
    subject = "test-user-id"
    # Token that expired 5 minutes ago
    expired_token = create_access_token(
        subject=subject, expires_delta=timedelta(minutes=-5)
    )
    decoded = decode_jwt_token(expired_token)
    assert decoded is None


def test_fernet_token_encryption() -> None:
    raw_github_token = "gho_16C7e42F292c6912E7710c838347Ae178B4a"
    encrypted = encrypt_token(raw_github_token)

    assert encrypted != raw_github_token
    assert isinstance(encrypted, str)

    decrypted = decrypt_token(encrypted)
    assert decrypted == raw_github_token


def test_github_webhook_signature_verification() -> None:
    secret = "my-webhook-secret-key"
    payload = b'{"action": "opened", "issue": {"number": 42}}'

    # Correct signature
    mac = hmac.new(secret.encode(), msg=payload, digestmod=hashlib.sha256).hexdigest()
    valid_header = f"sha256={mac}"
    assert verify_github_signature(payload, valid_header, secret) is True

    # Tampered payload
    tampered_payload = b'{"action": "closed", "issue": {"number": 42}}'
    assert verify_github_signature(tampered_payload, valid_header, secret) is False

    # Invalid header format
    assert verify_github_signature(payload, "invalid_header", secret) is False
    assert verify_github_signature(payload, None, secret) is False
