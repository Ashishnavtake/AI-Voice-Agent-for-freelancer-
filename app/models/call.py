from pydantic import BaseModel, Field


class CallCreateResponse(BaseModel):
    call_sid: str = Field(description="Unique Twilio Call SID")
    status: str = Field(description="Call creation status")
    to: str = Field(description="Lead phone number")
    from_number: str = Field(description="Twilio caller ID")
    webhook_url: str = Field(description="Public Twilio webhook URL used for this call")


class CallStatusUpdate(BaseModel):
    call_sid: str
    status: str
    duration_seconds: int | None = None
