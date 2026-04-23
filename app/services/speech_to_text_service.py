from app.core.config import Settings
from app.models.speech import TranscriptResult


class SpeechToTextService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def transcribe(self, speech_result: str | None, confidence: str | None = None) -> TranscriptResult:
        provider = self.settings.stt_provider.lower()

        if provider == "twilio":
            return self._transcribe_from_twilio(speech_result, confidence)

        return self._transcribe_from_twilio(speech_result, confidence)

    def _transcribe_from_twilio(
        self,
        speech_result: str | None,
        confidence: str | None,
    ) -> TranscriptResult:
        text = (speech_result or "").strip()
        parsed_confidence = None

        if confidence:
            try:
                parsed_confidence = float(confidence)
            except ValueError:
                parsed_confidence = None

        return TranscriptResult(
            provider="twilio",
            text=text,
            confidence=parsed_confidence,
            is_empty=not bool(text),
        )
