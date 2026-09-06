import hashlib
import hmac
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from cryptography.fernet import Fernet
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

from app.core.config import settings

password_hash = PasswordHash((Argon2Hasher(),))


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return password_hash.hash(password)


def create_access_token(
    subject: str | Any, expires_delta: timedelta | None = None
) -> str:
    if expires_delta:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire = datetime.now(UTC) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    to_encode = {"exp": expire, "sub": str(subject)}
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )
    return encoded_jwt


def decode_jwt_token(token: str) -> str | None:
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        token_sub = payload.get("sub")
        return str(token_sub) if token_sub is not None else None
    except jwt.PyJWTError:
        return None


# --- Fernet Symmetric Encryption for GitHub Tokens ---


_fallback_fernet_key: bytes | None = None


def _get_fernet() -> Fernet:
    global _fallback_fernet_key
    if settings.FERNET_KEY:
        try:
            return Fernet(settings.FERNET_KEY.encode())
        except Exception:
            pass
    if _fallback_fernet_key is None:
        _fallback_fernet_key = Fernet.generate_key()
    return Fernet(_fallback_fernet_key)


def encrypt_token(plain_token: str) -> str:
    """Encrypt sensitive OAuth tokens before storing them in PostgreSQL."""
    return _get_fernet().encrypt(plain_token.encode()).decode()


def decrypt_token(encrypted_token: str) -> str:
    """Decrypt sensitive OAuth tokens for API calls to GitHub."""
    return _get_fernet().decrypt(encrypted_token.encode()).decode()


# --- GitHub Webhook Constant-Time HMAC Signature Validation ---


def verify_github_signature(
    payload: bytes, signature_header: str | None, secret: str
) -> bool:
    """
    Validate incoming GitHub webhook X-Hub-Signature-256 header using constant-time comparison.
    """
    if not signature_header or not secret:
        return False

    parts = signature_header.split("=")
    if len(parts) != 2 or parts[0] != "sha256":
        return False

    expected_mac = hmac.new(
        secret.encode(), msg=payload, digestmod=hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(parts[1], expected_mac)
