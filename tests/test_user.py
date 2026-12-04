import pytest
from httpx import AsyncClient
from sqlalchemy import delete, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


@pytest.mark.asyncio
async def test_me_without_token(client: AsyncClient) -> None:

    response = await client.get("/users/me")

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}


@pytest.mark.asyncio
async def test_me_with_invalid_token(client: AsyncClient) -> None:

    response = await client.get("/users/me", headers={"Authorization": "Bearer not-a-real-token"})

    assert response.status_code == 401
    assert response.json() == {"detail": "Could not validate credentials"}
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.asyncio
async def test_me_with_valid_token(
    client: AsyncClient, registered_user: dict[str, str], tokens: dict[str, str]
) -> None:

    response = await client.get(
        "/users/me", headers={"Authorization": f"Bearer {tokens['access_token']}"}
    )

    assert response.status_code == 200
    assert response.json()["username"] == registered_user["username"]
    assert "hashed_password" not in response.text


@pytest.mark.asyncio
async def test_me_deactivated_user(
    client: AsyncClient,
    test_session: AsyncSession,
    registered_user: dict[str, str],
    tokens: dict[str, str],
) -> None:

    await test_session.execute(
        update(User).where(User.username == registered_user["username"]).values(is_active=False)
    )

    await test_session.commit()

    response = await client.get(
        "/users/me", headers={"Authorization": f"Bearer {tokens['access_token']}"}
    )

    assert response.status_code == 403
    assert response.json() == {"detail": "User deactivated"}


@pytest.mark.asyncio
async def test_me_deleted_user(
    client: AsyncClient,
    test_session: AsyncSession,
    registered_user: dict[str, str],
    tokens: dict[str, str],
) -> None:

    await test_session.execute(delete(User).where(User.username == registered_user["username"]))

    await test_session.commit()

    response = await client.get(
        "/users/me", headers={"Authorization": f"Bearer {tokens['access_token']}"}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Could not validate credentials"}
