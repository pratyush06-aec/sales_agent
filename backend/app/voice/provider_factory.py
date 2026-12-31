from app.voice.base import VoiceProvider
from app.voice.livekit_twilio_adapter import LiveKitTwilioAdapter


def get_voice_provider() -> VoiceProvider:
    return LiveKitTwilioAdapter()
