from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies.auth import get_current_user
from app.dependencies.db import get_session
from app.models.user import User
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
