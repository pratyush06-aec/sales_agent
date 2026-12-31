"""LiveKit real-time voice agent worker config & runtime blueprint.

Uses:
  - STT: Deepgram (DEEPGRAM_MODEL, default nova-3-general, en-IN/hi)
  - TTS: Sarvam AI streaming (SARVAM_TTS_MODEL=bulbul:v3, SARVAM_TTS_SPEAKER=shreya)
  - Primary LLM: Groq (GROQ_MODEL, default openai/gpt-oss-120b)
  - Fallback LLM: Gemini (GEMINI_MODEL, default gemini-2.5-flash)
  - Server Room: LiveKit (LIVEKIT_URL / LIVEKIT_API_KEY / LIVEKIT_API_SECRET)
  - Outbound Calling: Twilio SIP trunk (LIVEKIT_SIP_TRUNK_ID)
"""

from app.core.config import get_settings
from app.voice.prompt_builder import build_voice_system_prompt


def build_worker_runtime_config(customer_name: str | None = None, preferred_bhk: str | None = None) -> dict:
    """Returns the validated stack configuration for a LiveKit voice room session."""
    s = get_settings()
    return {
        "stt": {"provider": "deepgram", "model": s.deepgram_model, "languages": ["en-IN", "hi"], "configured": bool(s.deepgram_api_key)},
        "tts": {"provider": "sarvam", "model": s.sarvam_tts_model, "speaker": s.sarvam_tts_speaker, "streaming": True, "configured": bool(s.sarvam_api_key)},
        "llm_primary": {"provider": "groq", "model": s.groq_model, "configured": bool(s.groq_api_key)},
        "llm_fallback": {"provider": "gemini", "model": s.gemini_model, "configured": bool(s.gemini_api_key)},
        "room": {"provider": "livekit", "url": s.livekit_url, "sip_trunk_id": s.livekit_sip_trunk_id, "configured": bool(s.livekit_url and s.livekit_api_key and s.livekit_api_secret)},
        "outbound": {"provider": "twilio_sip", "from_number": s.twilio_from_number, "configured": bool(s.twilio_account_sid and s.twilio_auth_token)},
        "system_prompt": build_voice_system_prompt(customer_name=customer_name, preferred_bhk=preferred_bhk),
    }
