from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints


class UploaderShort(BaseModel):
    id: int
    username: str


class TrackRead(BaseModel):
    id: int
    title: str
    duration: int
    created_at: datetime
    uploader: UploaderShort
    likes_count: int


class TrackCreate(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    duration: int = Field(ge=1, le=360000)
