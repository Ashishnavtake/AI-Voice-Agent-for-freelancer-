from urllib.parse import urlencode
import logging

from fastapi import APIRouter, Depends, Form, Query, Response

from app.core.config import Settings, get_settings
from app.models.call import CallStatusUpdate
from app.services.ai_conversation_service import AIConversationService
from app.services.conversation_memory import conversation_memory_service
from app.services.lead_qualification_service import lead_qualification_service
from app.services.speech_to_text_service import SpeechToTextService
from app.services.text_to_speech_service import TextToSpeechService
from app.views.twiml import (
    build_call_end_response,
    build_followup_response,
    build_no_speech_response,
    build_outbound_greeting_response,
)


router = APIRouter(prefix="/api/voice", tags=["voice"])
logger = logging.getLogger(__name__)


@router.post("/outbound")
async def outbound_voice_webhook(
    call_sid: str = Form(alias="CallSid"),
    name: str = Query(default="there"),
    service: str = Query(default="your project"),
    company: str | None = Query(default=None),
    settings: Settings = Depends(get_settings),
) -> Response:
    logger.info(
        "Outbound voice webhook hit for call_sid=%s lead=%s service=%s company=%s",
        call_sid,
        name,
        service,
        company,
    )
    conversation_memory_service.get_or_create_session(
        call_sid=call_sid,
        lead_name=name,
        service=service,
        company=company,
    )
    conversation_memory_service.update_call_status(call_sid=call_sid, call_status="in-progress")
    tts_service = TextToSpeechService(settings)
    gather_query_string = urlencode(
        {
            "name": name,
            "service": service,
            "company": company or settings.owner_company,
        }
    )
    gather_action_url = f"{settings.app_base_url}/api/voice/gather?{gather_query_string}"
    intro_playback = tts_service.synthesize(
        f"Hi {name}, {settings.owner_name} this side from {company or settings.owner_company}. "
        f"I am calling regarding your {service} requirement."
    )
    first_question_playback = tts_service.synthesize(
        "Just wanted to understand your requirement quickly. What exactly are you looking to build?"
    )
    conversation_memory_service.add_turn(
        call_sid=call_sid,
        speaker="assistant",
        text=f"{intro_playback.text} {first_question_playback.text}",
    )
    twiml = build_outbound_greeting_response(
        intro_playback=intro_playback,
        first_question_playback=first_question_playback,
        gather_action_url=gather_action_url,
    )
    logger.info("Returning outbound webhook TwiML for call_sid=%s: %s", call_sid, twiml)
    return Response(content=twiml, media_type="application/xml")


@router.post("/gather")
async def process_speech_input(
    call_sid: str = Form(alias="CallSid"),
    speech_result: str | None = Form(default=None, alias="SpeechResult"),
    digits: str | None = Form(default=None, alias="Digits"),
    confidence: str | None = Form(default=None, alias="Confidence"),
    name: str = Query(default="there"),
    service: str = Query(default="your project"),
    company: str | None = Query(default=None),
    settings: Settings = Depends(get_settings),
) -> Response:
    logger.info(
        "Gather webhook hit for call_sid=%s speech_result=%r digits=%r confidence=%r lead=%s",
        call_sid,
        speech_result,
        digits,
        confidence,
        name,
    )
    session = conversation_memory_service.get_or_create_session(
        call_sid=call_sid,
        lead_name=name,
        service=service,
        company=company,
    )
    gather_query_string = urlencode(
        {
            "name": name,
            "service": service,
            "company": company or settings.owner_company,
        }
    )
    gather_action_url = f"{settings.app_base_url}/api/voice/gather?{gather_query_string}"
    stt_service = SpeechToTextService(settings)
    tts_service = TextToSpeechService(settings)
    transcript = stt_service.transcribe(speech_result=speech_result, confidence=confidence)

    if digits and not transcript.text:
        logger.info("DTMF input received for call_sid=%s digits=%s", call_sid, digits)
        transcript.text = f"DTMF:{digits}"
        transcript.is_empty = False

    if transcript.is_empty:
        logger.info("Empty transcript received for call_sid=%s", call_sid)
        session = conversation_memory_service.increment_no_speech(call_sid=call_sid)
        if session.no_speech_count >= 2:
            closing_playback = tts_service.synthesize(
                "No problem, maybe this is not a good time. I will follow up on WhatsApp. Thank you."
            )
            conversation_memory_service.add_turn(
                call_sid=call_sid,
                speaker="assistant",
                text=closing_playback.text or "",
            )
            conversation_memory_service.update_call_status(call_sid=call_sid, call_status="completed")
            twiml = build_call_end_response(closing_playback)
            logger.info("Ending call after repeated silence for call_sid=%s", call_sid)
            return Response(content=twiml, media_type="application/xml")

        twiml = build_no_speech_response(
            retry_playback=tts_service.synthesize(
                "Sorry, I could not catch that properly. Can you say that once again?"
            ),
            gather_action_url=gather_action_url,
        )
        logger.info("Returning no-speech retry TwiML for call_sid=%s: %s", call_sid, twiml)
        return Response(content=twiml, media_type="application/xml")

    conversation_memory_service.add_turn(call_sid=call_sid, speaker="user", text=transcript.text)
    session = conversation_memory_service.update_qualification(
        call_sid=call_sid,
        qualification=lead_qualification_service.extract_from_latest_user_turn(session),
    )

    ai_service = AIConversationService(settings)
    ai_reply = ai_service.generate_reply(session)
    logger.info(
        "AI reply generated for call_sid=%s should_end=%s text=%r",
        call_sid,
        ai_reply.should_end_call,
        ai_reply.reply_text,
    )
    merged_qualification = session.qualification.model_copy(
        update=ai_reply.qualification.model_dump(exclude_none=True)
    )
    interest_ready_session = session.model_copy(
        update={"qualification": merged_qualification}
    )
    updated_session = conversation_memory_service.update_qualification(
        call_sid=call_sid,
        qualification=lead_qualification_service.infer_interest_level(interest_ready_session),
        is_completed=ai_reply.should_end_call,
    )
    conversation_memory_service.add_turn(call_sid=call_sid, speaker="assistant", text=ai_reply.reply_text)
    ai_playback = tts_service.synthesize(ai_reply.reply_text)

    if updated_session.is_completed:
        conversation_memory_service.update_call_status(call_sid=call_sid, call_status="completed")
        twiml = build_call_end_response(ai_playback)
        logger.info("Returning call end TwiML for call_sid=%s: %s", call_sid, twiml)
    else:
        twiml = build_followup_response(
            reply_playback=ai_playback,
            gather_action_url=gather_action_url,
        )
        logger.info("Returning followup TwiML for call_sid=%s: %s", call_sid, twiml)

    return Response(content=twiml, media_type="application/xml")


@router.post("/status")
async def call_status_webhook(
    call_sid: str = Form(alias="CallSid"),
    call_status: str = Form(alias="CallStatus"),
    call_duration: str | None = Form(default=None, alias="CallDuration"),
) -> CallStatusUpdate:
    logger.info(
        "Status callback received call_sid=%s status=%s duration=%s",
        call_sid,
        call_status,
        call_duration,
    )
    conversation_memory_service.update_call_status(call_sid=call_sid, call_status=call_status)
    return CallStatusUpdate(
        call_sid=call_sid,
        status=call_status,
        duration_seconds=int(call_duration) if call_duration else None,
    )
