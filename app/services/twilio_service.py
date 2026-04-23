from urllib.parse import urlencode
import logging

from twilio.jwt.access_token import AccessToken
from twilio.jwt.access_token.grants import VoiceGrant
from twilio.rest import Client

from app.core.config import Settings
from app.models.call import CallCreateResponse
from app.models.conversation import BrowserTokenResponse, HumanTakeoverResponse
from app.models.lead import LeadCreateRequest
from app.models.speech import TTSPlayback
from app.views.twiml import (
    build_browser_takeover_response,
    build_human_takeover_response,
    build_outbound_greeting_response,
)


logger = logging.getLogger(__name__)


class TwilioService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = Client(settings.twilio_account_sid, settings.twilio_auth_token)

    def create_outbound_call(self, lead: LeadCreateRequest) -> CallCreateResponse:
        if not self.settings.app_base_url.startswith("https://"):
            raise ValueError("APP_BASE_URL must be a public HTTPS URL for Twilio webhooks.")

        query_string = urlencode(
            {
                "name": lead.name,
                "service": lead.service,
                "company": lead.company or self.settings.owner_company,
            }
        )
        gather_action_url = f"{self.settings.app_base_url}/api/voice/gather?{query_string}"
        status_callback_url = f"{self.settings.app_base_url}/api/voice/status"
        intro_playback = TTSPlayback(
            provider="twilio",
            mode="say",
            text=(
                f"Hi {lead.name}, this is {self.settings.owner_name} from "
                f"{lead.company or self.settings.owner_company}. "
                f"I am calling about your {lead.service} requirement."
            ),
            voice=self.settings.default_twilio_voice,
            language=self.settings.default_language,
        )
        first_question_playback = TTSPlayback(
            provider="twilio",
            mode="say",
            text="Just wanted to understand your requirement quickly. What are you looking to build?",
            voice=self.settings.default_twilio_voice,
            language=self.settings.default_language,
        )
        opening_twiml = build_outbound_greeting_response(
            intro_playback=intro_playback,
            first_question_playback=first_question_playback,
            gather_action_url=gather_action_url,
        )
        logger.info(
            "Creating outbound call to %s from %s with status callback %s and gather url %s",
            lead.phone_number,
            self.settings.twilio_phone_number,
            status_callback_url,
            gather_action_url,
        )
        logger.info("Opening TwiML for outbound call: %s", opening_twiml)

        call = self.client.calls.create(
            to=lead.phone_number,
            from_=self.settings.twilio_phone_number,
            twiml=opening_twiml,
            status_callback=status_callback_url,
            status_callback_method="POST",
            status_callback_event=["initiated", "ringing", "answered", "completed"],
        )
        logger.info("Twilio call created sid=%s status=%s", call.sid, call.status)

        return CallCreateResponse(
            call_sid=call.sid,
            status=call.status,
            to=lead.phone_number,
            from_number=self.settings.twilio_phone_number,
            webhook_url=gather_action_url,
        )

    def transfer_call_to_human(self, call_sid: str, transfer_to: str | None = None) -> HumanTakeoverResponse:
        target_number = transfer_to or self.settings.human_takeover_number
        if not target_number:
            raise ValueError("Set HUMAN_TAKEOVER_NUMBER in .env or send transfer_to in the request.")

        twiml = build_human_takeover_response(target_number)
        call = self.client.calls(call_sid).update(twiml=twiml)

        return HumanTakeoverResponse(
            call_sid=call.sid,
            transfer_to=target_number,
            status=call.status,
            mode="phone",
        )

    def transfer_call_to_browser_client(
        self,
        call_sid: str,
        client_identity: str | None = None,
    ) -> HumanTakeoverResponse:
        target_identity = client_identity or self.settings.browser_client_identity
        if not target_identity:
            raise ValueError("Set BROWSER_CLIENT_IDENTITY in .env or send client_identity in the request.")

        twiml = build_browser_takeover_response(target_identity)
        call = self.client.calls(call_sid).update(twiml=twiml)

        return HumanTakeoverResponse(
            call_sid=call.sid,
            transfer_to=target_identity,
            status=call.status,
            mode="browser",
        )

    def create_browser_access_token(
        self,
        identity: str | None = None,
        expires_in_seconds: int = 3600,
    ) -> BrowserTokenResponse:
        if not self.settings.twilio_api_key_sid or not self.settings.twilio_api_key_secret:
            raise ValueError("Set TWILIO_API_KEY_SID and TWILIO_API_KEY_SECRET in .env for browser calling.")
        if not self.settings.twilio_twiml_app_sid:
            raise ValueError("Set TWILIO_TWIML_APP_SID in .env for browser calling.")

        token_identity = identity or self.settings.browser_client_identity
        voice_grant = VoiceGrant(
            outgoing_application_sid=self.settings.twilio_twiml_app_sid,
            incoming_allow=True,
        )
        token = AccessToken(
            self.settings.twilio_account_sid,
            self.settings.twilio_api_key_sid,
            self.settings.twilio_api_key_secret,
            identity=token_identity,
            ttl=expires_in_seconds,
        )
        token.add_grant(voice_grant)
        raw_token = token.to_jwt()

        return BrowserTokenResponse(
            identity=token_identity,
            token=raw_token.decode("utf-8") if isinstance(raw_token, bytes) else raw_token,
            expires_in_seconds=expires_in_seconds,
        )
