from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = Field(default="AI Voice Onboarding Agent", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")
    app_base_url: str = Field(alias="APP_BASE_URL")

    twilio_account_sid: str = Field(alias="TWILIO_ACCOUNT_SID")
    twilio_auth_token: str = Field(alias="TWILIO_AUTH_TOKEN")
    twilio_phone_number: str = Field(alias="TWILIO_PHONE_NUMBER")

    owner_name: str = Field(default="Ashish", alias="OWNER_NAME")
    owner_company: str = Field(default="AP Creations", alias="OWNER_COMPANY")
    groq_api_key: str | None = Field(default=None, alias="GROQ_API_KEY")
    groq_model: str = Field(default="llama-3.3-70b-versatile", alias="GROQ_MODEL")
    stt_provider: str = Field(default="twilio", alias="STT_PROVIDER")
    tts_provider: str = Field(default="twilio", alias="TTS_PROVIDER")
    default_language: str = Field(default="en-IN", alias="DEFAULT_LANGUAGE")
    default_twilio_voice: str = Field(default="alice", alias="DEFAULT_TWILIO_VOICE")
    human_takeover_number: str | None = Field(default=None, alias="HUMAN_TAKEOVER_NUMBER")
    twilio_api_key_sid: str | None = Field(default=None, alias="TWILIO_API_KEY_SID")
    twilio_api_key_secret: str | None = Field(default=None, alias="TWILIO_API_KEY_SECRET")
    twilio_twiml_app_sid: str | None = Field(default=None, alias="TWILIO_TWIML_APP_SID")
    browser_client_identity: str = Field(default="dashboard_operator", alias="BROWSER_CLIENT_IDENTITY")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
