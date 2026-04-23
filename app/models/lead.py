from pydantic import BaseModel, Field


class LeadCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100, description="Lead name")
    phone_number: str = Field(description="Lead phone number in E.164 format")
    service: str = Field(min_length=2, max_length=120, description="Requested service")
    company: str | None = Field(default=None, max_length=120, description="Lead company")
