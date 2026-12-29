from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, TrackNotFound
from app.models.track import Track
from app.models.user import User, UserRole
from app.repositories.track import TrackRepository
from app.schemas.pagination import Page
from app.schemas.track import TrackCreate, TrackRead, UploaderShort


class TrackService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.track_repo = TrackRepository(session)

    def _to_track_read(self, track: Track, user: User, likes_count: int) -> TrackRead:
        return TrackRead(
            id=track.id,
            title=track.title,
            duration=track.duration,
            created_at=track.created_at,
            uploader=UploaderShort(id=user.id, username=user.username),
            likes_count=likes_count,
        )

    async def create_track(self, user: User, data: TrackCreate) -> TrackRead:

        track = Track(
            user_id=user.id,
            title=data.title,
            duration=data.duration,
        )

        await self.track_repo.add(track)
        await self.session.commit()

        return self._to_track_read(track, user, 0)

    async def get_track(self, track_id: int) -> TrackRead:

        row = await self.track_repo.get_public_with_owner(track_id)

        if row is None:
            raise TrackNotFound

        track, user, likes = row

        return self._to_track_read(track, user, likes)

    async def get_tracks(self, page: int, size: int) -> Page[TrackRead]:

        offset = (page - 1) * size

        rows = await self.track_repo.get_tracks(offset, size)

        items: list[TrackRead] = []

        for track, user, likes in rows:
            items.append(self._to_track_read(track, user, likes))

        total = await self.track_repo.count_tracks()

        tracks = Page[TrackRead](items=items, total=total, page=page, size=size)

        return tracks

    async def delete_by_id(self, track_id: int, user: User) -> None:

        row = await self.track_repo.get_public_with_owner(track_id)

        if row is None:
            raise TrackNotFound

        track, _, _ = row

        if user.id != track.user_id and user.role != UserRole.ADMIN:
            raise ForbiddenError

        await self.track_repo.delete(track)
        await self.session.commit()
