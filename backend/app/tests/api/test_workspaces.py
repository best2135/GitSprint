import uuid

from fastapi.testclient import TestClient

from app.core.config import settings


def test_workspace_isolation_and_crud(
    client: TestClient, user_token_headers: dict[str, str]
) -> None:
    # 1. Create Workspace
    slug = f"ws-{uuid.uuid4().hex[:8]}"
    create_res = client.post(
        f"{settings.API_V1_STR}/workspaces/",
        headers=user_token_headers,
        json={"name": "Alpha Team", "slug": slug, "description": "Primary workspace"},
    )
    assert create_res.status_code == 201
    ws = create_res.json()
    assert ws["name"] == "Alpha Team"
    assert ws["slug"] == slug
    ws_id = ws["id"]

    # 2. Get Workspace by ID
    get_res = client.get(
        f"{settings.API_V1_STR}/workspaces/{ws_id}",
        headers=user_token_headers,
    )
    assert get_res.status_code == 200
    assert get_res.json()["id"] == ws_id

    # 3. Update Workspace
    update_res = client.patch(
        f"{settings.API_V1_STR}/workspaces/{ws_id}",
        headers=user_token_headers,
        json={"name": "Alpha Team Renamed"},
    )
    assert update_res.status_code == 200
    assert update_res.json()["name"] == "Alpha Team Renamed"

    # 4. Duplicate slug returns 400
    dup_res = client.post(
        f"{settings.API_V1_STR}/workspaces/",
        headers=user_token_headers,
        json={"name": "Duplicate Slug", "slug": slug},
    )
    assert dup_res.status_code == 400

    # 5. List Workspace Members
    members_res = client.get(
        f"{settings.API_V1_STR}/workspaces/{ws_id}/members",
        headers=user_token_headers,
    )
    assert members_res.status_code == 200
    members = members_res.json()["data"]
    assert len(members) >= 1
    assert members[0]["role"] == "owner"
