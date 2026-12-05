from sqlalchemy.ext.asyncio import AsyncSession

from app.models.track import Track
from app.models.user import User
from app.repositories.track import TrackRepository
from app.schemas.track import TrackCreate, TrackRead, UploaderShort


class TrackService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.track_repo = TrackRepository(session)

    async def create_track(self, user: User, date: TrackCreate) -> TrackRead:

        track = Track(
            user_id=user.id,
            title=date.title,
            duration=date.duration,
        )

        await self.track_repo.add(track)
        await self.session.commit()

        track_read = TrackRead(
            id=track.id,
            title=track.title,
            duration=track.duration,
            created_at=track.created_at,
            uploader=UploaderShort(
                id=user.id,
                username=user.username,
            ),
        )

        return track_read
