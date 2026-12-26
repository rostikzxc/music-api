from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies.auth import get_current_user
from app.dependencies.db import get_session
from app.models.user import User
from app.services.like import LikeService

router = APIRouter(tags=["likes"])

INT32_MAX = 2**31 - 1


@router.put("/tracks/{track_id}/like", status_code=204)
async def like(
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[User, Depends(get_current_user)],
    track_id: Annotated[int, Path(ge=1, le=INT32_MAX)],
) -> None:
    service = LikeService(session)

    return await service.like(user, track_id)


@router.delete("/tracks/{track_id}/like", status_code=204)
async def unlike(
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[User, Depends(get_current_user)],
    track_id: Annotated[int, Path(ge=1, le=INT32_MAX)],
) -> None:
    service = LikeService(session)

    return await service.unlike(user, track_id)
