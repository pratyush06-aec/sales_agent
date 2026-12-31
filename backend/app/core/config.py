from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env", ".env.local", "../.env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_name: str = "PropertyConnect API"
    allowed_origins: str = "http://localhost:3000"

    # Neon PostgreSQL target DB; SQLite fallback for isolated local dev/tests
    database_url: str = "sqlite:///./propertyconnect_dev.db"

    # Clerk Auth
    clerk_issuer_url: str = ""
    clerk_jwks_url: str = ""
    clerk_secret_key: str = ""
    allowed_sales_emails: str = ""
    dev_auth_bypass: bool = True

    # Voice stack: LiveKit (room) + Twilio (outbound) + Deepgram (STT) + Sarvam (streaming TTS)

    livekit_url: str = ""
    livekit_api_key: str = ""
    livekit_api_secret: str = ""
    livekit_sip_trunk_id: str = ""

    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_number: str = ""

    deepgram_api_key: str = ""
    deepgram_model: str = "nova-3-general"

    sarvam_api_key: str = ""
    sarvam_tts_model: str = "bulbul:v3"
    sarvam_tts_speaker: str = "shreya"

    # Primary intelligence (Groq) + Fallback intelligence (Gemini)
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    groq_api_base_url: str = "https://api.groq.com/openai/v1"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"

    # WhatsApp: Twilio WhatsApp Sandbox
    twilio_whatsapp_from: str = "whatsapp:+14155238886"
    sales_team_whatsapp_number: str = ""
    target_phone_number: str = ""

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def sales_email_allowlist(self) -> set[str]:
        return {e.strip().lower() for e in self.allowed_sales_emails.split(",") if e.strip()}

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()
