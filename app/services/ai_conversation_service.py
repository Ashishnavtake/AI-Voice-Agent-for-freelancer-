import json
import logging

from groq import Groq
from groq import APIConnectionError, APIStatusError, APITimeoutError, RateLimitError

from app.core.config import Settings
from app.models.conversation import AIConversationReply, ConversationSession, LeadQualification


logger = logging.getLogger(__name__)


class AIConversationService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = (
            Groq(api_key=settings.groq_api_key)
            if settings.groq_api_key
            else None
        )

    def generate_reply(self, session: ConversationSession) -> AIConversationReply:
        if not self.client:
            return self._fallback_reply(session)

        transcript = "\n".join(
            f"{turn.speaker}: {turn.text}"
            for turn in session.turns[-12:]
        )
        known_details = {
            "lead_name": session.lead_name,
            "service": session.service,
            "company": session.company,
            "qualification": session.qualification.model_dump(),
        }

        try:
            completion = self.client.chat.completions.create(
                model=self.settings.groq_model,
                temperature=0.5,
                response_format={"type": "json_object"},
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are Ashish from AP Creations, an Indian freelancer doing a discovery call for a client lead. "
                            "Sound friendly, professional, confident, and slightly casual like a real freelancer speaking on a client call. "
                            "Use natural Indian-English phrasing and light Hinglish when it feels natural. "
                            "You can use fillers like okay, got it, makes sense, haan, yeah, right. "
                            "Never say you are an AI. "
                            "Ask only one question at a time. "
                            "Keep the spoken reply to 1 or 2 short sentences. "
                            "Do not sound salesy or robotic. Sound like a human founder or freelancer qualifying a lead. "
                            "Your goal is to understand requirement, budget, timeline, and interest level. "
                            "When enough details are collected, politely suggest a WhatsApp follow-up or meeting. "
                            "Return valid JSON with keys: reply_text, should_end_call, qualification. "
                            "The qualification object must contain requirement, budget, timeline, interest_level. "
                            "Use null for missing values."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Known details: {json.dumps(known_details)}\n"
                            f"Conversation so far:\n{transcript or 'No conversation yet.'}\n"
                            "Generate the next spoken reply."
                        ),
                    },
                ],
            )
        except (APIConnectionError, APITimeoutError, RateLimitError, APIStatusError) as exc:
            logger.warning("Groq request failed, using fallback reply instead: %s", exc)
            return self._fallback_reply(session)

        content = completion.choices[0].message.content or "{}"
        logger.info("Raw Groq response for call_sid=%s: %r", session.call_sid, content)

        # Strip markdown code fences that some Llama models add around JSON
        stripped = content.strip()
        if stripped.startswith("```"):
            lines = stripped.splitlines()
            stripped = "\n".join(
                line for line in lines if not line.strip().startswith("```")
            ).strip()

        try:
            parsed = json.loads(stripped)
        except (json.JSONDecodeError, ValueError) as exc:
            logger.warning("Groq response is not valid JSON for call_sid=%s: %s | raw=%r", session.call_sid, exc, content)
            return self._fallback_reply(session)

        try:
            qual_raw = parsed.get("qualification") or {}
            # Normalize interest_level casing: Groq may return "hot" / "HIGH" / "warm"
            if isinstance(qual_raw.get("interest_level"), str):
                qual_raw["interest_level"] = qual_raw["interest_level"].capitalize()
            qualification = LeadQualification.model_validate(qual_raw)
            reply_text = parsed.get("reply_text") or ""
            if not reply_text:
                logger.warning("Groq returned empty reply_text for call_sid=%s, falling back", session.call_sid)
                return self._fallback_reply(session)
            return AIConversationReply(
                reply_text=reply_text,
                should_end_call=bool(parsed.get("should_end_call", False)),
                qualification=qualification,
            )
        except (KeyError, TypeError, ValueError) as exc:
            logger.warning("Failed to parse Groq JSON fields for call_sid=%s: %s | parsed=%r", session.call_sid, exc, parsed)
            return self._fallback_reply(session)

    def _fallback_reply(self, session: ConversationSession) -> AIConversationReply:
        qualification = session.qualification

        if not qualification.requirement:
            return AIConversationReply(
                reply_text="Okay got it. Can you tell me what exactly you are planning to build?",
                qualification=qualification,
            )
        if not qualification.timeline:
            return AIConversationReply(
                reply_text="Makes sense. For this, what timeline are you roughly looking at?",
                qualification=qualification,
            )
        if not qualification.budget:
            return AIConversationReply(
                reply_text="Right, understood. Do you already have any rough budget range in mind for this?",
                qualification=qualification,
            )

        return AIConversationReply(
            reply_text=(
                "Perfect, that gives me a clear idea. "
                "I will share the next details on WhatsApp and we can do a quick call from there."
            ),
            should_end_call=True,
            qualification=qualification,
        )
