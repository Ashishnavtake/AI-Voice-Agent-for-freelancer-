from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import Settings, get_settings
from app.models.call import CallCreateResponse
from app.models.lead import LeadCreateRequest
from app.services.twilio_service import TwilioService


router = APIRouter(prefix="/api/leads", tags=["leads"])


@router.post(
    "/call",
    response_model=CallCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_outbound_call(
    payload: LeadCreateRequest,
    settings: Settings = Depends(get_settings),
) -> CallCreateResponse:
    try:
        twilio_service = TwilioService(settings)
        return twilio_service.create_outbound_call(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
