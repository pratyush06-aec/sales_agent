"""LiveKit Voice Agent Worker — Ananya (Mahima Palm Springs, Jaipur).

Stack:
  - Room: LiveKit Cloud
  - Outbound: Twilio SIP (LIVEKIT_SIP_TRUNK_ID / TWILIO_FROM_NUMBER)
  - STT: Deepgram (nova-3, language="multi" for natural Hinglish)
  - VAD: Silero (prewarmed once on worker startup)
  - LLM: Groq (openai/gpt-oss-120b via OpenAI-compatible API)
  - TTS: Sarvam AI streaming (/text-to-speech/stream, 16kHz linear PCM)

Run locally:
    cd D:\\sales_agent\\backend
    .\\.venv\\Scripts\\python.exe -m app.voice.agent_runner dev

Run in production (e.g. Railway):
    python -m app.voice.agent_runner start
"""

import asyncio
import json
import logging
import os
import sys
import uuid
from typing import Any

import httpx
from dotenv import load_dotenv

if sys.stdout and sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")
if sys.stderr and sys.stderr.encoding and sys.stderr.encoding.lower() != "utf-8":
    sys.stderr.reconfigure(encoding="utf-8")

from livekit import rtc
from livekit.agents import (
    DEFAULT_API_CONNECT_OPTIONS,
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    JobProcess,
    RunContext,
    cli,
    function_tool,
    tts,
)
from livekit.plugins import deepgram, openai, silero

from app.core.config import get_settings
from app.voice.livekit_twilio_adapter import AGENT_NAME
from app.voice.prompt_builder import build_voice_system_prompt

load_dotenv(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".env.local"), override=True)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("propertyconnect.agent")

BACKEND_BASE = os.getenv("BACKEND_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


class SarvamChunkedStream(tts.ChunkedStream):
    def __init__(self, *, sarvam_tts: "SarvamStreamingTTS", input_text: str, conn_options: Any):
        super().__init__(tts=sarvam_tts, input_text=input_text, conn_options=conn_options)
        self._sarvam = sarvam_tts

    async def _run(self, output_emitter: tts.AudioEmitter) -> None:
        if not self._sarvam.api_key:
            raise RuntimeError("SARVAM_API_KEY is not configured in .env.local.")

        payload = {
            "text": self._input_text,
            "target_language_code": "hi-IN",
            "speaker": self._sarvam.speaker,
            "model": self._sarvam._sarvam_model,
            "speech_sample_rate": 16000,
            "output_audio_codec": "linear16",
        }
        headers = {
            "api-subscription-key": self._sarvam.api_key,
            "Content-Type": "application/json",
        }
        output_emitter.initialize(
            request_id=str(uuid.uuid4()),
            sample_rate=16000,
            num_channels=1,
            mime_type="audio/pcm",
        )
        # Reuse shared httpx.AsyncClient to avoid 230ms SSL context stall per sentence
        client = self._sarvam.get_client()
        carry = b""
        async with client.stream(
            "POST",
            "https://api.sarvam.ai/text-to-speech/stream",
            headers=headers,
            json=payload,
        ) as resp:
            resp.raise_for_status()
            async for chunk in resp.aiter_bytes(chunk_size=4096):
                if not chunk:
                    continue
                data = carry + chunk
                if len(data) % 2:
                    carry, data = data[-1:], data[:-1]
                else:
                    carry = b""
                if data:
                    output_emitter.push(data)
        output_emitter.flush()


class SarvamStreamingTTS(tts.TTS):
    """Low-latency LiveKit TTS streaming chunks from Sarvam AI /text-to-speech/stream."""

    def __init__(self, api_key: str, model: str = "bulbul:v3", speaker: str = "shreya"):
        super().__init__(capabilities=tts.TTSCapabilities(streaming=False), sample_rate=16000, num_channels=1)
        self.api_key, self._sarvam_model, self.speaker = api_key, model, speaker
        self._client: httpx.AsyncClient | None = None

    def get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=20.0)
        return self._client

    def synthesize(self, text: str, *, conn_options: Any = DEFAULT_API_CONNECT_OPTIONS) -> SarvamChunkedStream:
        return SarvamChunkedStream(sarvam_tts=self, input_text=text, conn_options=conn_options)


async def _post_json(path: str, body: dict[str, Any]) -> str:
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(f"{BACKEND_BASE}{path}", json=body)
            return f"ok ({r.status_code})" if r.is_success else f"error ({r.status_code})"
    except Exception as exc:
        logger.warning("POST %s failed: %s", path, exc)
        return "logged_locally"


class AnanyaAssistant(Agent):
    def __init__(self, lead_id: int | None, customer_name: str, preferred_bhk: str) -> None:
        self._lead_id = lead_id
        super().__init__(instructions=build_voice_system_prompt(customer_name, preferred_bhk))

    @function_tool
    async def save_lead_details(
        self, context: RunContext, customer_intent: str = "UNKNOWN", configuration: str = "",
        budget: str = "", purchase_timeline: str = "UNKNOWN", site_visit_interest: bool = False, objections: str = "",
    ) -> str:
        """Save customer requirements captured during the call."""
        if not self._lead_id:
            return "Lead ID unavailable."
        await _post_json("/api/voice/tools/save-lead-details", {
            "lead_id": self._lead_id, "customer_intent": customer_intent,
            "configuration": configuration or None, "budget": budget or None,
            "purchase_timeline": purchase_timeline, "site_visit_interest": site_visit_interest,
            "objections": [o.strip() for o in objections.split(",") if o.strip()],
        })
        return "Lead details saved."

    @function_tool
    async def request_callback(self, context: RunContext, preferred_callback_time: str, reason: str) -> str:
        """Raise a human callback request."""
        if not self._lead_id:
            return "Lead ID unavailable."
        await _post_json("/api/voice/tools/request-callback", {"lead_id": self._lead_id, "preferred_callback_time": preferred_callback_time, "reason": reason})
        return "Callback logged."

    @function_tool
    async def update_call_outcome(self, context: RunContext, outcome: str, opt_out: bool = False, notes: str = "") -> str:
        """Record final call outcome (INTERESTED, NOT_INTERESTED, CALLBACK_REQUESTED, SITE_VISIT_REQUESTED, UNREACHABLE)."""
        if not self._lead_id:
            return "Lead ID unavailable."
        await _post_json("/api/voice/tools/update-call-outcome", {"lead_id": self._lead_id, "outcome": outcome, "opt_out": opt_out, "notes": notes})
        return f"Outcome recorded: {outcome}."

    @function_tool
    async def request_human_assistance(self, context: RunContext, reason: str) -> str:
        """Escalate unverified questions to a human sales rep."""
        if not self._lead_id:
            return "Lead ID unavailable."
        await _post_json("/api/voice/tools/request-human-assistance", {"lead_id": self._lead_id, "reason": reason})
        return "Human assistance raised."


server = AgentServer()


def prewarm(proc: JobProcess) -> None:
    proc.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm


@server.rtc_session(agent_name=AGENT_NAME)
async def ananya_session(ctx: JobContext) -> None:
    s = get_settings()
    meta = json.loads(ctx.job.metadata) if ctx.job.metadata else {}
    lead_id = meta.get("lead_id")
    customer_name = meta.get("customer_name") or "ji"
    preferred_bhk = meta.get("preferred_bhk") or "3 BHK / 4 BHK"
    room_name = meta.get("room_name") or ctx.room.name
    transcript_lines: list[str] = []
    greeted = False

    sarvam_tts = SarvamStreamingTTS(
        api_key=s.sarvam_api_key,
        model=s.sarvam_tts_model,
        speaker=s.sarvam_tts_speaker,
    )
    session = AgentSession(
        # Stream interim words immediately so Groq preemptively prepares the reply
        stt=deepgram.STT(
            api_key=s.deepgram_api_key,
            model="nova-3",
            language="multi",
            interim_results=True,
            endpointing_ms=250,
        ),
        # Use ultra-fast 20b model for live voice turns (120b stays for post-call JSON extraction)
        llm=openai.LLM(
            api_key=s.groq_api_key,
            base_url=s.groq_api_base_url,
            model="openai/gpt-oss-20b",
            temperature=0.25,
        ),
        tts=sarvam_tts,
        vad=ctx.proc.userdata["vad"],
        preemptive_generation=True,
        min_endpointing_delay=0.25,
        max_endpointing_delay=1.2,
    )

    @session.on("conversation_item_added")
    def _on_item(ev: Any) -> None:
        item = getattr(ev, "item", None)
        if item and getattr(item, "text_content", None):
            transcript_lines.append(f"{getattr(item, 'role', 'speaker')}: {item.text_content}")

    await session.start(agent=AnanyaAssistant(lead_id, customer_name, preferred_bhk), room=ctx.room)
    await ctx.connect()
    # Warm Sarvam HTTP/TLS pool upfront so first reply hits ~290ms warm TTFB
    sarvam_tts.get_client()

    async def delayed_greeting() -> None:
        nonlocal greeted
        if greeted:
            return
        greeted = True
        logger.info("SIP participant joined — greeting in 0.4s.")
        await asyncio.sleep(0.4)
        try:
            logger.info("Speaking greeting via Sarvam TTS (%s)...", s.sarvam_tts_speaker)
            await session.say(
                f"Hello! Namaste, main Ananya bol rahi hoon Mahima Palm Springs, Jaipur ki taraf se. "
                f"Kya meri baat {customer_name} ji se ho rahi hai?",
                allow_interruptions=True,
            )
            logger.info("Greeting queued successfully.")
        except Exception as exc:
            logger.exception("Initial greeting failed: %s", exc)

    @ctx.room.on("participant_connected")
    def on_join(p: rtc.RemoteParticipant) -> None:
        if p.kind == rtc.ParticipantKind.PARTICIPANT_KIND_SIP:
            asyncio.create_task(delayed_greeting())

    @ctx.room.on("disconnected")
    def on_disconnect(*_args: Any, **_kwargs: Any) -> None:
        if not transcript_lines:
            return
        sip_p = next((p for p in ctx.room.remote_participants.values() if p.kind == rtc.ParticipantKind.PARTICIPANT_KIND_SIP), None)
        call_id = ((sip_p.attributes.get("sip.callID") or sip_p.attributes.get("sip.callId")) if sip_p else None) or room_name
        asyncio.create_task(_post_json("/api/webhooks/voice", {
            "provider_call_id": call_id, "room_name": room_name, "lead_id": lead_id,
            "status": "completed", "duration": len(transcript_lines) * 6,
            "transcript": "\n".join(transcript_lines),
        }))

    if any(p.kind == rtc.ParticipantKind.PARTICIPANT_KIND_SIP for p in ctx.room.remote_participants.values()):
        asyncio.create_task(delayed_greeting())


if __name__ == "__main__":
    s = get_settings()
    os.environ.setdefault("LIVEKIT_URL", s.livekit_url)
    os.environ.setdefault("LIVEKIT_API_KEY", s.livekit_api_key)
    os.environ.setdefault("LIVEKIT_API_SECRET", s.livekit_api_secret)
    cli.run_app(server)
