from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies.auth import get_current_user
from app.dependencies.db import get_session
from app.models.user import User
from app.schemas.pagination import Page
from app.schemas.track import TrackCreate, TrackRead
from app.services.track import TrackService

router = APIRouter(prefix="/tracks", tags=["tracks"])

INT32_MAX = 2**31 - 1


@router.post("", response_model=TrackRead, status_code=201)
async def create(
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[User, Depends(get_current_user)],
    data: TrackCreate,
) -> TrackRead:
    service = TrackService(session)

    return await service.create_track(user, data)


@router.get("/{track_id}", response_model=TrackRead)
async def get_track(
    session: Annotated[AsyncSession, Depends(get_session)],
    track_id: Annotated[int, Path(ge=1, le=INT32_MAX)],
) -> TrackRead:
    service = TrackService(session)

    return await service.get_track(track_id)


@router.get("", response_model=Page[TrackRead])
async def get_tracks(
    session: Annotated[AsyncSession, Depends(get_session)],
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 15,
) -> Page[TrackRead]:
    service = TrackService(session)

    tracks = await service.get_tracks(page, size)

    return tracks


@router.delete("/{track_id}", status_code=204)
async def delete_by_id(
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[User, Depends(get_current_user)],
    track_id: Annotated[int, Path(ge=1, le=INT32_MAX)],
) -> None:
    service = TrackService(session)

    await service.delete_by_id(track_id, user)
