from pydantic import BaseModel, Field, field_validator
from typing import Optional


class AIClipRequest(BaseModel):
    source: str = "youtube"
    url: str
    max_clips: int = Field(default=5, ge=1, le=20)
    aspect_ratio: str = "9:16"
    caption_style: str = "word_pop"
    min_duration: int = Field(default=20, ge=5, le=180)
    max_duration: int = Field(default=60, ge=10, le=300)
    language: Optional[str] = None
    campaign_url: Optional[str] = Field(default=None, max_length=2048)
    campaign_title: Optional[str] = Field(default=None, max_length=160)
    campaign_brief: Optional[str] = Field(default=None, max_length=12000)

    @field_validator("source")
    @classmethod
    def validate_source(cls, value):
        if value not in {"youtube", "drive"}:
            raise ValueError("source must be 'youtube' or 'drive'")
        return value

    @field_validator("aspect_ratio")
    @classmethod
    def validate_aspect_ratio(cls, value):
        if value not in {"9:16", "1:1", "16:9"}:
            raise ValueError("aspect_ratio must be 9:16, 1:1, or 16:9")
        return value

    @field_validator("max_duration")
    @classmethod
    def validate_duration_range(cls, value, info):
        minimum = info.data.get("min_duration", 20)
        if value < minimum:
            raise ValueError("max_duration must be greater than or equal to min_duration")
        return value


class ClipCandidate(BaseModel):
    start: float
    end: float
    score: int
    title: str
    hook: str
    reason: str
    transcript: str
    file: Optional[str] = None


class AIJob(BaseModel):
    id: str
    status: str
    progress: int = 0
    stage: str = "queued"
    error: Optional[str] = None
    clips: list[ClipCandidate] = Field(default_factory=list)
