from typing import Literal

from pydantic import BaseModel, Field


class TranscriptResult(BaseModel):
    provider: str
    text: str = Field(default="")
    confidence: float | None = None
    is_empty: bool = False


class TTSPlayback(BaseModel):
    provider: str
    mode: Literal["say", "play"] = "say"
    text: str | None = None
    audio_url: str | None = None
    voice: str | None = None
    language: str | None = None
