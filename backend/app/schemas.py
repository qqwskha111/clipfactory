from datetime import datetime
from typing import Optional, Literal

from pydantic import BaseModel, Field, ConfigDict


Aspect = Literal["9:16", "16:9", "1:1"]
Genre = Literal["auto", "podcast", "lecture", "vlog", "sport"]


class JobCreate(BaseModel):
    url: str
    title: Optional[str] = None
    clips_count: int = Field(default=5, ge=1, le=50)
    min_duration: float = Field(default=8, ge=2, le=120)
    max_duration: float = Field(default=35, ge=5, le=300)
    aspect: str = "9:16"
    genre: str = "auto"
    subtitles: bool = False
    use_llm: bool = True
    detect_scenes: bool = True
    language: Optional[str] = None


class ClipRead(BaseModel):
    id: int
    index: int
    start: float
    end: float
    duration: float
    title: Optional[str] = None
    text: Optional[str] = None
    score: Optional[float] = None
    url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    subtitle_url: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class JobRead(BaseModel):
    id: str
    title: Optional[str] = None
    source_type: str
    source_url: Optional[str] = None
    status: str
    progress: int
    error: Optional[str] = None
    params: dict
    created_at: datetime
    started_at: Optional[datetime] = None
    estimated_duration: Optional[int] = None
    clips: list[ClipRead] = []

    model_config = ConfigDict(from_attributes=True)