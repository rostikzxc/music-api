class MusicError(Exception):
    status_code: int = 500
    detail: str = "Internal server error"
    headers: dict[str, str] | None = None


class UsernameTaken(MusicError):
    status_code = 409
    detail = "Username already taken"


class InvalidCredentials(MusicError):
    status_code = 401
    detail = "Invalid username or password"
    headers = {"WWW-Authenticate": "Bearer"}


class UserDeactivated(MusicError):
    status_code = 403
    detail = "User deactivated"


class InvalidToken(MusicError):
    status_code = 401
    detail = "Could not validate credentials"
    headers = {"WWW-Authenticate": "Bearer"}


class TrackNotFound(MusicError):
    status_code = 404
    detail = "Track not found"


class ForbiddenError(MusicError):
    status_code = 403
    detail = "Only the owner or an admin can do this"
