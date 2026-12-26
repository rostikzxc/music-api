from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import TrackNotFound
from app.models.user import User
from app.repositories.like import LikeRepository
from app.repositories.track import TrackRepository


class LikeService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.like_repo = LikeRepository(session)
        self.track_repo = TrackRepository(session)

    async def like(self, user: User, track_id: int) -> None:

        row = await self.track_repo.get_public_with_owner(track_id)

        if row is None:
            raise TrackNotFound

        await self.like_repo.like(user.id, track_id)
        await self.session.commit()

    async def unlike(self, user: User, track_id: int) -> None:

        row = await self.track_repo.get_public_with_owner(track_id)

        if row is None:
            raise TrackNotFound

        await self.like_repo.unlike(user.id, track_id)
        await self.session.commit()
