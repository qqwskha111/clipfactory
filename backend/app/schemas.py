from datetime import datetime
from pydantic import BaseModel, Field

class JobCreate(BaseModel):
    url: str
    title: str | None = None
    clips_count: int = 5
    min_duration: float = 8
    max_duration: float = 35
    aspect: str = "9:16"
    genre: str = "auto"
    subtitles: bool = False
    use_llm: bool = True
    detect_scenes: bool = True
    language: str | None = None

class ClipRead(BaseModel):
    id: int
    index: int
    start: float
    end: float
    duration: float
    title: str | None
    text: str | None
    score: float | None
    url: str | None
    thumbnail_url: str | None
    subtitle_url: str | None
    model_config = {"from_attributes": True}

class JobRead(BaseModel):
    id: str
    title: str | None
    source_type: str
    status: str
    progress: int
    error: str | None
    params: dict
    clips: list[ClipRead]
    created_at: datetime
    started_at: datetime | None
    paused: bool
    estimated_duration: int | None
    project_id: str | None = None
    episode_index: int | None = None
    model_config = {"from_attributes": True}

class ProjectIn(BaseModel):
    title: str = Field(max_length=120)
    prompt: str = Field("", max_length=500)
    format: str = "serial"

class ProjectOut(BaseModel):
    id: str
    title: str
    format: str
    episode_count: int
    episodes: list[dict]

class EpisodeIn(BaseModel):
    prompt: str = Field(max_length=500)
    script: dict | None = None
    hd: bool = False

class CartoonIn(BaseModel):
    prompt: str = Field("", max_length=500)
    script: dict | None = None
    hd: bool = False
    voice: str | None = None
    format: str = "what_if"

class CartoonScriptIn(BaseModel):
    prompt: str = Field(max_length=500)
    format: str = "what_if"
    project_id: str | None = None