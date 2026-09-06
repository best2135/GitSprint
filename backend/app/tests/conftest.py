from collections.abc import AsyncGenerator, Generator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.api.deps import get_db, get_redis
from app.core.config import settings
from app.core.rate_limit import limiter
from app.core.security import create_access_token, get_password_hash
from app.main import app
from app.models.user import User

settings.ENVIRONMENT = "test"
limiter.enabled = False


class FakeRedis:
    def __init__(self) -> None:
        self.store: dict[str, str] = {}

    async def get(self, key: str) -> str | None:
        return self.store.get(key)

    async def set(self, key: str, value: str, ex: int | None = None) -> bool:
        self.store[key] = value
        return True

    async def delete(self, *keys: str) -> int:
        count = 0
        for k in keys:
            if k in self.store:
                del self.store[k]
                count += 1
        return count

    async def aclose(self) -> None:
        pass


@pytest.fixture(name="fake_redis", scope="session")
def fake_redis_fixture() -> FakeRedis:
    return FakeRedis()


@pytest.fixture(name="session")
def session_fixture() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    SQLModel.metadata.drop_all(engine)


@pytest.fixture(name="client")
def client_fixture(
    session: Session, fake_redis: FakeRedis
) -> Generator[TestClient, None, None]:
    def get_db_override() -> Session:
        return session

    async def get_redis_override() -> AsyncGenerator[Any, None]:
        yield fake_redis

    app.dependency_overrides[get_db] = get_db_override
    app.dependency_overrides[get_redis] = get_redis_override

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture(name="normal_user")
def normal_user_fixture(session: Session) -> User:
    user = User(
        email="developer@example.com",
        full_name="GitSprint Developer",
        hashed_password=get_password_hash("password123"),
        is_active=True,
        is_superuser=False,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@pytest.fixture(name="user_token_headers")
def user_token_headers_fixture(normal_user: User) -> dict[str, str]:
    token = create_access_token(subject=normal_user.id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(name="superuser")
def superuser_fixture(session: Session) -> User:
    user = User(
        email="admin@example.com",
        full_name="GitSprint Superuser",
        hashed_password=get_password_hash("adminsecret"),
        is_active=True,
        is_superuser=True,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@pytest.fixture(name="superuser_token_headers")
def superuser_token_headers_fixture(superuser: User) -> dict[str, str]:
    token = create_access_token(subject=superuser.id)
    return {"Authorization": f"Bearer {token}"}
