from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field


class ConversationTurn(BaseModel):
    speaker: Literal["assistant", "user"]
    text: str = Field(min_length=1)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class LeadQualification(BaseModel):
    requirement: str | None = None
    budget: str | None = None
    timeline: str | None = None
    interest_level: Literal["Hot", "Warm", "Cold"] | None = None


class ConversationSession(BaseModel):
    call_sid: str
    lead_name: str
    service: str
    company: str | None = None
    turns: list[ConversationTurn] = Field(default_factory=list)
    qualification: LeadQualification = Field(default_factory=LeadQualification)
    is_completed: bool = False
    call_status: str = "created"
    no_speech_count: int = 0
    last_user_transcript: str | None = None
    last_assistant_reply: str | None = None
    human_takeover_requested: bool = False
    transfer_target: str | None = None
    browser_client_identity: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AIConversationReply(BaseModel):
    reply_text: str = Field(description="A short human-like reply to speak to the lead")
    should_end_call: bool = Field(default=False)
    qualification: LeadQualification = Field(default_factory=LeadQualification)


class ConversationSessionSummary(BaseModel):
    call_sid: str
    lead_name: str
    service: str
    company: str | None = None
    call_status: str
    is_completed: bool
    no_speech_count: int
    last_user_transcript: str | None = None
    last_assistant_reply: str | None = None
    human_takeover_requested: bool = False
    transfer_target: str | None = None
    browser_client_identity: str | None = None
    qualification: LeadQualification
    updated_at: datetime


class HumanTakeoverRequest(BaseModel):
    mode: Literal["browser", "phone"] = "browser"
    transfer_to: str | None = None
    client_identity: str | None = None


class HumanTakeoverResponse(BaseModel):
    call_sid: str
    transfer_to: str
    status: str
    mode: Literal["browser", "phone"] = "browser"


class BrowserTokenResponse(BaseModel):
    identity: str
    token: str
    expires_in_seconds: int
