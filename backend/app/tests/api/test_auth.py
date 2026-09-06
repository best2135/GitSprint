from fastapi.testclient import TestClient

from app.core.config import settings
from app.models.user import User


def test_health_check(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "project": settings.PROJECT_NAME}


def test_register_user(client: TestClient) -> None:
    response = client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={
            "email": "newuser@example.com",
            "password": "Password123!",
            "full_name": "New Developer",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "newuser@example.com"
    assert data["full_name"] == "New Developer"
    assert "hashed_password" not in data
    assert "id" in data


def test_register_duplicate_email(client: TestClient, normal_user: User) -> None:
    response = client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={
            "email": normal_user.email,
            "password": "Password123!",
            "full_name": "Another Name",
        },
    )
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]


def test_login_access_token_success(client: TestClient, normal_user: User) -> None:
    response = client.post(
        f"{settings.API_V1_STR}/auth/login/access-token",
        data={
            "username": normal_user.email,
            "password": "password123",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == normal_user.email


def test_login_access_token_wrong_password(
    client: TestClient, normal_user: User
) -> None:
    response = client.post(
        f"{settings.API_V1_STR}/auth/login/access-token",
        data={
            "username": normal_user.email,
            "password": "wrongpassword",
        },
    )
    assert response.status_code == 400
    assert "Incorrect email or password" in response.json()["detail"]


def test_read_user_me(
    client: TestClient, user_token_headers: dict[str, str], normal_user: User
) -> None:
    response = client.get(
        f"{settings.API_V1_STR}/users/me",
        headers=user_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == normal_user.email
    assert data["full_name"] == normal_user.full_name


def test_update_user_me(client: TestClient, user_token_headers: dict[str, str]) -> None:
    response = client.patch(
        f"{settings.API_V1_STR}/users/me",
        headers=user_token_headers,
        json={"full_name": "Updated Dev Name"},
    )
    assert response.status_code == 200
    assert response.json()["full_name"] == "Updated Dev Name"


def test_refresh_token(client: TestClient, user_token_headers: dict[str, str]) -> None:
    response = client.post(
        f"{settings.API_V1_STR}/auth/refresh-token",
        headers=user_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_github_authorize_without_client_id(client: TestClient) -> None:
    original_client_id = settings.GITHUB_CLIENT_ID
    try:
        settings.GITHUB_CLIENT_ID = ""
        response = client.get(f"{settings.API_V1_STR}/auth/github/authorize")
        assert response.status_code == 503
    finally:
        settings.GITHUB_CLIENT_ID = original_client_id


def test_github_authorize_with_client_id(client: TestClient) -> None:
    original_client_id = settings.GITHUB_CLIENT_ID
    try:
        settings.GITHUB_CLIENT_ID = "mock-github-client-id"
        response = client.get(f"{settings.API_V1_STR}/auth/github/authorize")
        assert response.status_code == 200
        data = response.json()
        assert "authorization_url" in data
        assert "mock-github-client-id" in data["authorization_url"]
        assert "state" in data
    finally:
        settings.GITHUB_CLIENT_ID = original_client_id
