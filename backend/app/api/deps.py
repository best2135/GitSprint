from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from redis.asyncio import Redis
from sqlmodel import Session

from app.core.config import settings
from app.core.db import get_db
from app.core.redis import get_redis
from app.core.security import decode_jwt_token
from app.models.user import User

if TYPE_CHECKING:
    RedisClient = Redis[str]
else:
    RedisClient = Redis

__all__ = [
    "get_db",
    "get_redis",
    "SessionDep",
    "TokenDep",
    "RedisDep",
    "CurrentUserDep",
    "CurrentSuperuserDep",
    "get_current_user",
    "get_current_active_superuser",
]

reusable_oauth2 = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/login/access-token"
)

SessionDep = Annotated[Session, Depends(get_db)]
TokenDep = Annotated[str, Depends(reusable_oauth2)]
RedisDep = Annotated[RedisClient, Depends(get_redis)]


def get_current_user(session: SessionDep, token: TokenDep) -> User:
    sub = decode_jwt_token(token)
    if not sub:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        user_uuid = uuid.UUID(sub)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user token identifier",
        ) from None

    user = session.get(User, user_uuid)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user",
        )
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


def get_current_active_superuser(current_user: CurrentUserDep) -> User:
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The user doesn't have enough privileges",
        )
    return current_user


CurrentSuperuserDep = Annotated[User, Depends(get_current_active_superuser)]
