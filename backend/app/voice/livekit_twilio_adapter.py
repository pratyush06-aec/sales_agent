"""LiveKit server room + agent dispatch + Twilio SIP outbound calling adapter.

Follows the proven dispatch-first pattern from pratyush06-aec/callmi:
1. Dispatch named agent (`propertyconnect-ananya`) into room
2. Brief 2s settle so the agent joins BEFORE the phone rings
3. Dial customer via Twilio SIP using TWILIO_FROM_NUMBER from .env.local
"""

import json
import secrets
import time
from datetime import datetime, timedelta, timezone

import httpx
import jwt
from fastapi import HTTPException, status

from app.core.config import get_settings
from app.voice.base import OutboundCallRequest, OutboundCallResponse, VoiceProvider

AGENT_NAME = "propertyconnect-ananya"


def _livekit_token(api_key: str, api_secret: str, room_name: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "iss": api_key,
        "sub": "propertyconnect-backend",
        "nbf": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=5)).timestamp()),
        "video": {"roomCreate": True, "room": room_name, "roomAdmin": True},
        "sip": {"admin": True, "call": True},
    }
    return jwt.encode(payload, api_secret, algorithm="HS256")


class LiveKitTwilioAdapter(VoiceProvider):
    """Creates a LiveKit room, dispatches Ananya, waits 2s, then dials via Twilio SIP."""

    def start_outbound_call(self, request: OutboundCallRequest) -> OutboundCallResponse:
        s = get_settings()
        if not (s.livekit_url and s.livekit_api_key and s.livekit_api_secret and s.livekit_sip_trunk_id):
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                "LiveKit/Twilio SIP credentials are not configured.",
            )

        room_name = f"outbound-{request.lead_ref.lower()}-{secrets.token_hex(3)}"
        http_base = s.livekit_url.replace("wss://", "https://").replace("ws://", "http://").rstrip("/")
        headers = {
            "Authorization": f"Bearer {_livekit_token(s.livekit_api_key, s.livekit_api_secret, room_name)}",
            "Content-Type": "application/json",
        }
        metadata = json.dumps({
            "lead_id": request.lead_id,
            "lead_ref": request.lead_ref,
            "customer_name": request.customer_name,
            "preferred_bhk": request.preferred_bhk or "3 BHK / 4 BHK",
            "room_name": room_name,
        })

        # 1. Dispatch agent first so Ananya is ready in the room before pickup
        try:
            dispatch_resp = httpx.post(
                f"{http_base}/twirp/livekit.AgentDispatchService/CreateDispatch",
                json={"room": room_name, "agent_name": AGENT_NAME, "metadata": metadata},
                headers=headers,
                timeout=15.0,
            )
            dispatch_resp.raise_for_status()
        except httpx.HTTPError as exc:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"LiveKit agent dispatch failed: {exc}") from exc

        # Let the worker accept the job before ringing the customer
        time.sleep(2)

        # 2. Dial the customer via Twilio SIP using configured TWILIO_FROM_NUMBER
        sip_body = {
            "sip_trunk_id": s.livekit_sip_trunk_id,
            "sip_call_to": request.customer_phone,
            "room_name": room_name,
            "participant_identity": request.customer_phone,
            "participant_name": request.customer_name,
        }
        if s.twilio_from_number:
            sip_body["sip_number"] = s.twilio_from_number.strip()

        try:
            resp = httpx.post(
                f"{http_base}/twirp/livekit.SIP/CreateSIPParticipant",
                json=sip_body,
                headers=headers,
                timeout=20.0,
            )
            resp.raise_for_status()
            data = resp.json()
        except httpx.HTTPError as exc:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"LiveKit/Twilio SIP call failed: {exc}") from exc

        call_id = str(data.get("sip_call_id") or data.get("participant_id") or room_name)
        return OutboundCallResponse(
            provider="livekit_twilio",
            provider_call_id=call_id,
            status="CALL_QUEUED",
            is_mock=False,
            raw_response={**data, "room_name": room_name, "agent_name": AGENT_NAME},
        )
