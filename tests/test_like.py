from collections.abc import Awaitable, Callable

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.like import Like
from app.models.user import User

INT32_MAX = 2**31 - 1


@pytest.mark.asyncio
async def test_like_success(
    client: AsyncClient,
    create_user: Callable[[str], Awaitable[dict[str, str]]],
    test_session: AsyncSession,
) -> None:

    owner_user = await create_user("test_owner")
    another_user = await create_user("test_user")

    owner_auth = {"Authorization": f"Bearer {owner_user['access_token']}"}
    user_auth = {"Authorization": f"Bearer {another_user['access_token']}"}

    create_track = await client.post(
        "/tracks", json={"title": "test_track_name", "duration": 60}, headers=owner_auth
    )

    assert create_track.status_code == 201, create_track.text

    track_id = create_track.json()["id"]

    like_track = await client.put(f"/tracks/{track_id}/like", headers=user_auth)

    assert like_track.status_code == 204, like_track.text

    user = await client.get("/users/me", headers=user_auth)

    assert user.status_code == 200, user.text

    user_id = user.json()["id"]

    count_rows = await test_session.execute(
        select(func.count())
        .select_from(Like)
        .where(Like.user_id == user_id, Like.track_id == track_id)
    )

    rows = count_rows.scalar_one()

    assert rows == 1


@pytest.mark.asyncio
async def test_like_by_owner(
    client: AsyncClient, tokens: dict[str, str], test_session: AsyncSession
) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    create_track = await client.post(
        "/tracks", json={"title": "test_track_name", "duration": 60}, headers=auth
    )

    assert create_track.status_code == 201, create_track.text

    track_id = create_track.json()["id"]
    user_id = create_track.json()["uploader"]["id"]

    like_track = await client.put(f"/tracks/{track_id}/like", headers=auth)

    assert like_track.status_code == 204, like_track.text

    count_rows = await test_session.execute(
        select(func.count())
        .select_from(Like)
        .where(Like.user_id == user_id, Like.track_id == track_id)
    )

    rows = count_rows.scalar_one()

    assert rows == 1


@pytest.mark.asyncio
async def test_like_twice(
    client: AsyncClient, tokens: dict[str, str], test_session: AsyncSession
) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    create_track = await client.post(
        "/tracks", json={"title": "test_track_name", "duration": 60}, headers=auth
    )

    assert create_track.status_code == 201, create_track.text

    track_id = create_track.json()["id"]
    user_id = create_track.json()["uploader"]["id"]

    like_track = await client.put(f"/tracks/{track_id}/like", headers=auth)

    assert like_track.status_code == 204, like_track.text

    like_track = await client.put(f"/tracks/{track_id}/like", headers=auth)

    assert like_track.status_code == 204, like_track.text

    count_rows = await test_session.execute(
        select(func.count())
        .select_from(Like)
        .where(Like.user_id == user_id, Like.track_id == track_id)
    )

    rows = count_rows.scalar_one()

    assert rows == 1


@pytest.mark.asyncio
async def test_unlike_success(
    client: AsyncClient, tokens: dict[str, str], test_session: AsyncSession
) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    create_track = await client.post(
        "/tracks", json={"title": "test_track_name", "duration": 60}, headers=auth
    )

    assert create_track.status_code == 201, create_track.text

    track_id = create_track.json()["id"]
    user_id = create_track.json()["uploader"]["id"]

    like_track = await client.put(f"/tracks/{track_id}/like", headers=auth)

    assert like_track.status_code == 204, like_track.text

    unlike_track = await client.delete(f"/tracks/{track_id}/like", headers=auth)

    assert unlike_track.status_code == 204, unlike_track.text

    count_rows = await test_session.execute(
        select(func.count())
        .select_from(Like)
        .where(Like.user_id == user_id, Like.track_id == track_id)
    )

    rows = count_rows.scalar_one()

    assert rows == 0


@pytest.mark.asyncio
async def test_unlike_without_like(
    client: AsyncClient, tokens: dict[str, str], test_session: AsyncSession
) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    create_track = await client.post(
        "/tracks", json={"title": "test_track_name", "duration": 60}, headers=auth
    )

    assert create_track.status_code == 201, create_track.text

    track_id = create_track.json()["id"]
    user_id = create_track.json()["uploader"]["id"]

    unlike_track = await client.delete(f"/tracks/{track_id}/like", headers=auth)

    assert unlike_track.status_code == 204, unlike_track.text

    count_rows = await test_session.execute(
        select(func.count())
        .select_from(Like)
        .where(Like.user_id == user_id, Like.track_id == track_id)
    )

    rows = count_rows.scalar_one()

    assert rows == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("method", ["PUT", "DELETE"])
async def test_like_and_unlike_by_guest(
    client: AsyncClient, tokens: dict[str, str], test_session: AsyncSession, method: str
) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    create_track = await client.post(
        "/tracks", json={"title": "test_track_name", "duration": 60}, headers=auth
    )

    assert create_track.status_code == 201, create_track.text

    track_id = create_track.json()["id"]

    like_track = await client.request(method, f"/tracks/{track_id}/like")

    assert like_track.status_code == 401
    assert like_track.json() == {"detail": "Not authenticated"}


@pytest.mark.asyncio
@pytest.mark.parametrize("method", ["PUT", "DELETE"])
async def test_like_and_unlike_missing_track(
    client: AsyncClient,
    tokens: dict[str, str],
    test_session: AsyncSession,
    method: str,
) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    create_track = await client.post(
        "/tracks", json={"title": "test_track_name", "duration": 60}, headers=auth
    )

    assert create_track.status_code == 201, create_track.text

    like_track = await client.request(method, "/tracks/100/like", headers=auth)

    assert like_track.status_code == 404
    assert like_track.json() == {"detail": "Track not found"}


@pytest.mark.asyncio
@pytest.mark.parametrize("method", ["PUT", "DELETE"])
async def test_like_and_unlike_hidden_track(
    client: AsyncClient,
    create_user: Callable[[str], Awaitable[dict[str, str]]],
    test_session: AsyncSession,
    method: str,
) -> None:

    owner_user = await create_user("test_owner")
    another_user = await create_user("test_user")

    owner_auth = {"Authorization": f"Bearer {owner_user['access_token']}"}
    user_auth = {"Authorization": f"Bearer {another_user['access_token']}"}

    create_track = await client.post(
        "/tracks", json={"title": "test_track_name", "duration": 60}, headers=owner_auth
    )

    assert create_track.status_code == 201, create_track.text

    user_id = create_track.json()["uploader"]["id"]
    track_id = create_track.json()["id"]

    await test_session.execute(update(User).where(User.id == user_id).values(is_active=False))

    await test_session.commit()

    like_track = await client.request(method, f"/tracks/{track_id}/like", headers=user_auth)

    assert like_track.status_code == 404
    assert like_track.json() == {"detail": "Track not found"}


@pytest.mark.asyncio
@pytest.mark.parametrize("method", ["PUT", "DELETE"])
@pytest.mark.parametrize("track_id", [0, INT32_MAX + 1])
async def test_like_and_unlike_with_wrong_id(
    client: AsyncClient,
    tokens: dict[str, str],
    test_session: AsyncSession,
    method: str,
    track_id: int,
) -> None:

    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    create_track = await client.post(
        "/tracks", json={"title": "test_track_name", "duration": 60}, headers=auth
    )

    assert create_track.status_code == 201, create_track.text

    like_track = await client.request(method, f"/tracks/{track_id}/like", headers=auth)

    assert like_track.status_code == 422


@pytest.mark.asyncio
async def test_likes_count(
    client: AsyncClient,
    create_user: Callable[[str], Awaitable[dict[str, str]]],
) -> None:

    first_user = await create_user("first_test_user")
    second_user = await create_user("second_test_user")

    first_auth = {"Authorization": f"Bearer {first_user['access_token']}"}
    second_auth = {"Authorization": f"Bearer {second_user['access_token']}"}

    create_first_track = await client.post(
        "/tracks", json={"title": "test_first_track_name", "duration": 60}, headers=first_auth
    )

    assert create_first_track.status_code == 201

    first_track_id = create_first_track.json()["id"]

    create_second_track = await client.post(
        "/tracks", json={"title": "test_second_track_name", "duration": 60}, headers=first_auth
    )

    assert create_second_track.status_code == 201

    second_track_id = create_second_track.json()["id"]

    like_track_by_first_user = await client.put(
        f"/tracks/{first_track_id}/like", headers=first_auth
    )

    assert like_track_by_first_user.status_code == 204

    like_track_by_second_user = await client.put(
        f"/tracks/{first_track_id}/like", headers=second_auth
    )

    assert like_track_by_second_user.status_code == 204

    get_first_track = await client.get(f"/tracks/{first_track_id}")

    assert get_first_track.status_code == 200
    assert get_first_track.json()["likes_count"] == 2

    get_second_track = await client.get(f"/tracks/{second_track_id}")

    assert get_second_track.status_code == 200
    assert get_second_track.json()["likes_count"] == 0

    feed = await client.get("/tracks")

    assert feed.status_code == 200

    counts = {item["id"]: item["likes_count"] for item in feed.json()["items"]}

    assert counts == {first_track_id: 2, second_track_id: 0}
