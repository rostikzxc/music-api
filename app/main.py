from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.exceptions import MusicError
from app.routers.auth import router as auth_router
from app.routers.likes import router as likes_router
from app.routers.tracks import router as tracks_router
from app.routers.users import router as users_router

app = FastAPI(title="Music API")

app.include_router(auth_router)

app.include_router(users_router)

app.include_router(tracks_router)

app.include_router(likes_router)


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.exception_handler(MusicError)
async def music_error_handler(request: Request, exp: MusicError) -> JSONResponse:
    return JSONResponse(
        status_code=exp.status_code, content={"detail": exp.detail}, headers=exp.headers
    )
