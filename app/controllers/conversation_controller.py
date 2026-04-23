from fastapi import APIRouter, Depends, HTTPException

from app.core.config import Settings, get_settings
from app.models.conversation import (
    BrowserTokenResponse,
    ConversationSession,
    ConversationSessionSummary,
    HumanTakeoverRequest,
    HumanTakeoverResponse,
)
from app.services.conversation_memory import conversation_memory_service
from app.services.twilio_service import TwilioService


router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationSessionSummary])
async def list_conversations() -> list[ConversationSessionSummary]:
    return conversation_memory_service.list_sessions()


@router.get("/browser-token", response_model=BrowserTokenResponse)
async def get_browser_token(
    identity: str | None = None,
    settings: Settings = Depends(get_settings),
) -> BrowserTokenResponse:
    twilio_service = TwilioService(settings)
    try:
        return twilio_service.create_browser_access_token(identity=identity)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{call_sid}", response_model=ConversationSession)
async def get_conversation(call_sid: str) -> ConversationSession:
    session = conversation_memory_service.get_session(call_sid)
    if session is None:
        raise HTTPException(status_code=404, detail="Conversation session not found.")
    return session


@router.post("/{call_sid}/takeover", response_model=HumanTakeoverResponse)
async def trigger_human_takeover(
    call_sid: str,
    payload: HumanTakeoverRequest,
    settings: Settings = Depends(get_settings),
) -> HumanTakeoverResponse:
    session = conversation_memory_service.get_session(call_sid)
    if session is None:
        raise HTTPException(status_code=404, detail="Conversation session not found.")
    if session.is_completed:
        raise HTTPException(status_code=400, detail="This call is already completed.")

    twilio_service = TwilioService(settings)
    try:
        if payload.mode == "browser":
            transfer_response = twilio_service.transfer_call_to_browser_client(
                call_sid=call_sid,
                client_identity=payload.client_identity,
            )
        else:
            transfer_response = twilio_service.transfer_call_to_human(
                call_sid=call_sid,
                transfer_to=payload.transfer_to,
            )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    conversation_memory_service.mark_human_takeover(
        call_sid=call_sid,
        transfer_target=transfer_response.transfer_to,
        browser_client_identity=transfer_response.transfer_to if payload.mode == "browser" else None,
    )
    conversation_memory_service.add_turn(
        call_sid=call_sid,
        speaker="assistant",
        text=(
            f"Human takeover requested. Connecting the lead to browser client {transfer_response.transfer_to}."
            if payload.mode == "browser"
            else f"Human takeover requested. Connecting the lead to {transfer_response.transfer_to}."
        ),
    )
    return transfer_response
