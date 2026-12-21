from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from unittest.mock import ANY

import pytest
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.track import Track
from app.models.user import User, UserRole

INT32_MAX = 2**31 - 1


@pytest.mark.asyncio
async def test_track_success(client: AsyncClient, tokens: dict[str, str]) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    user = await client.get("/users/me", headers=auth)

    assert user.status_code == 200, user.text

    response = await client.post(
        "/tracks", json={"title": " test_track_name ", "duration": 60}, headers=auth
    )

    assert response.status_code == 201
    assert response.json() == {
        "id": ANY,
        "title": "test_track_name",
        "duration": 60,
        "created_at": ANY,
        "uploader": {"id": user.json()["id"], "username": user.json()["username"]},
    }


@pytest.mark.asyncio
async def test_track_without_token(client: AsyncClient) -> None:

    response = await client.post("/tracks", json={"title": "test_track_me", "duration": 60})

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.asyncio
async def test_track_ignores_user_id_from_body(
    client: AsyncClient,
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
    "body",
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


@pytest.mark.asyncio
async def test_get_track_success(
    client: AsyncClient,
    tokens: dict[str, str],
) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    create_track = await client.post(
        "/tracks",
        json={"title": "test_track_name", "duration": 60},
        headers=auth,
    )

    assert create_track.status_code == 201

    created = create_track.json()
    track_id = created["id"]
    user_id = created["uploader"]["id"]
    username = created["uploader"]["username"]

    response = await client.get(f"/tracks/{track_id}")

    assert response.status_code == 200
    assert response.json() == {
        "id": track_id,
        "title": "test_track_name",
        "duration": 60,
        "created_at": ANY,
        "uploader": {"id": user_id, "username": username},
    }


@pytest.mark.asyncio
async def test_get_track_unknown_id(
    client: AsyncClient,
) -> None:

    response = await client.get("/tracks/1")

    assert response.status_code == 404
    assert response.json() == {"detail": "Track not found"}


@pytest.mark.asyncio
async def test_get_track_deactivated_uploader(
    client: AsyncClient,
    test_session: AsyncSession,
    tokens: dict[str, str],
) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    create_track = await client.post(
        "/tracks",
        json={"title": "test_track_name", "duration": 60},
        headers=auth,
    )

    assert create_track.status_code == 201

    created = create_track.json()
    track_id = created["id"]
    username = created["uploader"]["username"]

    await test_session.execute(
        update(User).where(User.username == username).values(is_active=False)
    )

    await test_session.commit()

    response = await client.get(f"/tracks/{track_id}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Track not found"}


@pytest.mark.asyncio
async def test_get_track_id_exceeds_int_limit(
    client: AsyncClient,
) -> None:

    response = await client.get(f"/tracks/{INT32_MAX + 1}")

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_tracks_success(
    client: AsyncClient,
) -> None:

    response = await client.get("/tracks")

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "page": 1, "size": 15}


@pytest.mark.asyncio
async def test_get_tracks_with_items(
    client: AsyncClient,
    tokens: dict[str, str],
) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    create_track = await client.post(
        "/tracks",
        json={"title": "test_track_name", "duration": 60},
        headers=auth,
    )

    assert create_track.status_code == 201

    created = create_track.json()
    track_id = created["id"]
    user_id = created["uploader"]["id"]
    username = created["uploader"]["username"]

    response = await client.get("/tracks")

    assert response.status_code == 200
    assert response.json()["items"] == [
        {
            "id": track_id,
            "title": "test_track_name",
            "duration": 60,
            "created_at": ANY,
            "uploader": {"id": user_id, "username": username},
        },
    ]


@pytest.mark.asyncio
async def test_get_tracks_newest_first(
    client: AsyncClient,
    tokens: dict[str, str],
) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    create_first_track = await client.post(
        "/tracks",
        json={"title": "test_track_name", "duration": 60},
        headers=auth,
    )

    assert create_first_track.status_code == 201

    create_second_track = await client.post(
        "/tracks",
        json={"title": "test_track_name", "duration": 60},
        headers=auth,
    )

    assert create_second_track.status_code == 201

    first_track = create_first_track.json()
    second_track = create_second_track.json()

    response = await client.get("/tracks")

    assert response.status_code == 200
    assert response.json()["items"] == [second_track, first_track]


@pytest.mark.asyncio
async def test_get_tracks_by_bigger_id(
    client: AsyncClient,
    test_session: AsyncSession,
    tokens: dict[str, str],
) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    create_first_track = await client.post(
        "/tracks",
        json={"title": "test_track_name", "duration": 60},
        headers=auth,
    )

    assert create_first_track.status_code == 201

    first_track = create_first_track.json()
    track_id = first_track["id"]

    await test_session.execute(
        update(Track)
        .where(Track.id == track_id)
        .values(created_at=datetime(2026, 1, 1, 10, 0, tzinfo=UTC))
    )

    await test_session.commit()

    create_second_track = await client.post(
        "/tracks",
        json={"title": "test_track_name", "duration": 60},
        headers=auth,
    )

    assert create_second_track.status_code == 201

    second_track = create_second_track.json()
    track_id = second_track["id"]

    await test_session.execute(
        update(Track)
        .where(Track.id == track_id)
        .values(created_at=datetime(2026, 1, 1, 10, 0, tzinfo=UTC))
    )

    await test_session.commit()

    response = await client.get("/tracks")

    ids = [t["id"] for t in response.json()["items"]]

    assert response.status_code == 200
    assert ids == [second_track["id"], first_track["id"]]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "query",
    [{"page": 0, "size": 15}, {"page": 1, "size": 0}, {"page": 1, "size": 101}],
    ids=[
        "page_less_than_min_length_limit",
        "size_less_than_min_length_limit",
        "size_more_than_max_length_limit",
    ],
)
async def test_get_tracks_invalid_params(client: AsyncClient, query: dict[str, int]) -> None:

    response = await client.get("/tracks", params=query)

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_tracks_valid_params(
    client: AsyncClient,
    tokens: dict[str, str],
) -> None:
    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    created_ids = []
    for _ in range(3):
        response = await client.post(
            "/tracks",
            json={"title": "test_track_name", "duration": 60},
            headers=auth,
        )
        assert response.status_code == 201
        created_ids.append(response.json()["id"])

    expected = created_ids[::-1]

    first = await client.get("/tracks", params={"page": 1, "size": 2})
    second = await client.get("/tracks", params={"page": 2, "size": 2})
    third = await client.get("/tracks", params={"page": 3, "size": 2})

    assert first.status_code == 200
    assert second.status_code == 200
    assert third.status_code == 200

    f_ids = [t["id"] for t in first.json()["items"]]
    s_ids = [t["id"] for t in second.json()["items"]]
    t_ids = [t["id"] for t in third.json()["items"]]

    assert f_ids == expected[0:2]
    assert s_ids == expected[2:3]
    assert t_ids == []

    assert first.json()["total"] == 3
    assert second.json()["total"] == 3
    assert third.json()["total"] == 3

    assert first.json()["page"] == 1
    assert second.json()["page"] == 2
    assert third.json()["page"] == 3

    assert first.json()["size"] == 2
    assert second.json()["size"] == 2
    assert third.json()["size"] == 2


@pytest.mark.asyncio
async def test_get_tracks_deactivated_uploader(
    client: AsyncClient,
    test_session: AsyncSession,
    tokens: dict[str, str],
) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    create_track = await client.post(
        "/tracks",
        json={"title": "test_track_name", "duration": 60},
        headers=auth,
    )

    assert create_track.status_code == 201

    created = create_track.json()
    username = created["uploader"]["username"]

    await test_session.execute(
        update(User).where(User.username == username).values(is_active=False)
    )

    await test_session.commit()

    response = await client.get("/tracks")

    data = response.json()

    assert response.status_code == 200
    assert data["total"] == 0
    assert data["items"] == []


@pytest.mark.asyncio
async def test_delete_by_another_user(
    client: AsyncClient, create_user: Callable[[str], Awaitable[dict[str, str]]]
) -> None:

    user_a = await create_user("test_user1")
    user_b = await create_user("test_user2")

    auth_a = {"Authorization": f"Bearer {user_a['access_token']}"}
    auth_b = {"Authorization": f"Bearer {user_b['access_token']}"}

    create = await client.post(
        "/tracks",
        json={"title": "test_track_name", "duration": 60},
        headers=auth_a,
    )

    assert create.status_code == 201

    track_id = create.json()["id"]

    get_by_id = await client.get(f"/tracks/{track_id}")

    assert get_by_id.status_code == 200

    delete = await client.delete(
        f"/tracks/{track_id}",
        headers=auth_b,
    )

    assert delete.status_code == 403
    assert delete.json() == {"detail": "Only the owner or an admin can do this"}

    check_track = await client.get(f"/tracks/{track_id}")

    assert check_track.status_code == 200
    assert check_track.json()["title"] == "test_track_name"


@pytest.mark.asyncio
async def test_delete_success(client: AsyncClient, tokens: dict[str, str]) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    create = await client.post(
        "/tracks", json={"title": "test_track_name", "duration": 60}, headers=auth
    )

    assert create.status_code == 201

    track_id = create.json()["id"]

    check_track = await client.get(f"/tracks/{track_id}")

    assert check_track.status_code == 200
    assert check_track.json()["title"] == "test_track_name"

    delete = await client.delete(f"/tracks/{track_id}", headers=auth)

    assert delete.status_code == 204

    check_delete = await client.get(f"/tracks/{track_id}")

    assert check_delete.status_code == 404
    assert check_delete.json() == {"detail": "Track not found"}


@pytest.mark.asyncio
async def test_delete_by_admin(
    client: AsyncClient,
    test_session: AsyncSession,
    create_user: Callable[[str], Awaitable[dict[str, str]]],
) -> None:

    user = await create_user("test_user")
    admin = await create_user("test_admin")

    user_auth = {"Authorization": f"Bearer {user['access_token']}"}
    admin_auth = {"Authorization": f"Bearer {admin['access_token']}"}

    await test_session.execute(
        update(User).where(User.username == "test_admin").values(role=UserRole.ADMIN)
    )

    await test_session.commit()

    create = await client.post(
        "/tracks", json={"title": "test_track_name", "duration": 60}, headers=user_auth
    )

    assert create.status_code == 201

    track_id = create.json()["id"]

    get_by_id = await client.get(f"/tracks/{track_id}")

    assert get_by_id.status_code == 200

    delete = await client.delete(f"/tracks/{track_id}", headers=admin_auth)

    assert delete.status_code == 204

    check_delete = await client.get(f"/tracks/{track_id}")

    assert check_delete.status_code == 404
    assert check_delete.json() == {"detail": "Track not found"}


@pytest.mark.asyncio
async def test_delete_without_token(
    client: AsyncClient,
    tokens: dict[str, str],
) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    create = await client.post(
        "/tracks",
        json={"title": "test_track_name", "duration": 60},
        headers=auth,
    )

    assert create.status_code == 201

    track_id = create.json()["id"]

    get_by_id = await client.get(f"/tracks/{track_id}")

    assert get_by_id.status_code == 200

    delete = await client.delete(f"/tracks/{track_id}")

    assert delete.status_code == 401
    assert delete.json() == {"detail": "Not authenticated"}
    assert delete.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.asyncio
async def test_delete_wrong_id(client: AsyncClient, tokens: dict[str, str]) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    delete = await client.delete(f"/tracks/{60065}", headers=auth)

    assert delete.status_code == 404
    assert delete.json() == {"detail": "Track not found"}


@pytest.mark.asyncio
async def test_delete_with_deactivated_user(
    client: AsyncClient,
    test_session: AsyncSession,
    create_user: Callable[[str], Awaitable[dict[str, str]]],
) -> None:

    user = await create_user("test_user")
    admin = await create_user("test_admin")

    user_auth = {"Authorization": f"Bearer {user['access_token']}"}
    admin_auth = {"Authorization": f"Bearer {admin['access_token']}"}

    await test_session.execute(
        update(User).where(User.username == "test_admin").values(role=UserRole.ADMIN)
    )

    await test_session.commit()

    create = await client.post(
        "/tracks", json={"title": "test_track_name", "duration": 60}, headers=user_auth
    )

    assert create.status_code == 201

    track_id = create.json()["id"]

    get_by_id = await client.get(f"/tracks/{track_id}")

    assert get_by_id.status_code == 200

    await test_session.execute(
        update(User).where(User.username == "test_user").values(is_active=False)
    )

    await test_session.commit()

    delete = await client.delete(f"/tracks/{track_id}", headers=admin_auth)

    assert delete.status_code == 404
    assert delete.json() == {"detail": "Track not found"}


@pytest.mark.asyncio
async def test_delete_int32_max(client: AsyncClient, tokens: dict[str, str]) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    delete = await client.delete(f"/tracks/{INT32_MAX + 1}", headers=auth)

    assert delete.status_code == 422
