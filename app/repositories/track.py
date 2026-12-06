from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.track import Track
from app.models.user import User


class TrackRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, track: Track) -> Track:
        self.session.add(track)
        await self.session.flush()

        return track

    async def get_by_id(self, id: int) -> Track | None:
        stmt = select(Track).where(Track.id == id)
        result = await self.session.scalar(stmt)

        return result

    async def delete(self, track: Track) -> None:
        await self.session.delete(track)

    async def get_public_with_owner(self, track_id: int) -> tuple[Track, User] | None:
        stmt = (
            select(Track, User)
            .join(User, Track.user_id == User.id)
            .where(
                Track.id == track_id,
                User.is_active,
            )
        )

        result = await self.session.execute(stmt)

        row = result.one_or_none()

        return row
