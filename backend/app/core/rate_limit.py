from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings


def get_user_or_ip_key(request: Request) -> str:
    """
    Rate limit key builder:
    If request has an authenticated user state, limit by user id; otherwise limit by remote IP address.
    """
    user_id = getattr(request.state, "user_id", None)
    if user_id:
        return f"user:{user_id}"
    return str(get_remote_address(request))


limiter = Limiter(
    key_func=get_user_or_ip_key,
    storage_uri="memory://" if settings.ENVIRONMENT == "test" else settings.REDIS_URL,
    enabled=settings.ENVIRONMENT != "test",
)
