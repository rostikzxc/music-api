from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.like import Like


class LikeRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def like(self, user_id: int, track_id: int) -> None:

        await self.session.execute(
            insert(Like).values(user_id=user_id, track_id=track_id).on_conflict_do_nothing()
        )

    async def unlike(self, user_id: int, track_id: int) -> None:

        await self.session.execute(
            delete(Like).where(Like.user_id == user_id, Like.track_id == track_id)
        )
