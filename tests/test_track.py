from unittest.mock import ANY

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_track_success(
    client: AsyncClient, registered_user: dict[str, str], tokens: dict[str, str]
) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    user = await client.get("/users/me", headers=auth)

    assert user.status_code == 200, user.text

    response = await client.post(
        "/tracks", json={"title": " test_track_name ", "duration": 60}, headers=auth
    )

    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "title": "test_track_name",
        "duration": 60,
        "created_at": ANY,
        "uploader": {"id": user.json()["id"], "username": user.json()["username"]},
    }


@pytest.mark.asyncio
async def test_track_without_token(
    client: AsyncClient,
    registered_user: dict[str, str],
    tokens: dict[str, str],
) -> None:

    response = await client.post("/tracks", json={"title": "test_track_me", "duration": "60"})

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.asyncio
async def test_track_invalid_id(
    client: AsyncClient,
    registered_user: dict[str, str],
    tokens: dict[str, str],
) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    user = await client.get("/users/me", headers=auth)

    assert user.status_code == 200, user.text

    response = await client.post(
        "/tracks", json={"title": " test_track_name ", "duration": 60, "user_id": 999}, headers=auth
    )

    data = response.json()

    assert response.status_code == 201
    assert data["uploader"]["id"] == user.json()["id"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("body"),
    [
        {"title": " ", "duration": 60},
        {"title": "a" * 101, "duration": 60},
        {"title": "x", "duration": 0},
        {"title": "x", "duration": -5},
        {"title": "x", "duration": 360001},
        {"title": "x"},
        {"duration": 60},
    ],
    ids=[
        "empty_title",
        "title_more_than_max_length_limit",
        "duration_less_than_min_length_limit",
        "duration_negative",
        "duration_more_than_max_length_limit",
        "title_without_duration",
        "duration_without_title",
    ],
)
async def test_track_invalid(
    client: AsyncClient, tokens: dict[str, str], body: dict[str, str | int]
) -> None:

    response = await client.post(
        "/tracks", json=body, headers={"Authorization": f"Bearer {tokens['access_token']}"}
    )

    assert response.status_code == 422
