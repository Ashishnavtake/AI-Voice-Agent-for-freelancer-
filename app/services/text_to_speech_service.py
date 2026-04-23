from app.core.config import Settings
from app.models.speech import TTSPlayback


class TextToSpeechService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def synthesize(self, text: str) -> TTSPlayback:
        provider = self.settings.tts_provider.lower()

        if provider == "twilio":
            return self._build_twilio_playback(text)

        return self._build_twilio_playback(text)

    def _build_twilio_playback(self, text: str) -> TTSPlayback:
        return TTSPlayback(
            provider="twilio",
            mode="say",
            text=text,
            # For trial debugging, let Twilio use its safest default built-in voice settings.
            # This avoids unsupported voice/language combinations from ending the call before Gather.
            voice=None,
            language=None,
        )
