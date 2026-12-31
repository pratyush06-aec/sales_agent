import os
import secrets
import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./test_phase1.db"
os.environ["DEV_AUTH_BYPASS"] = "true"
os.environ["ALLOWED_SALES_EMAILS"] = "sales@example.com"

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

from app.core.database import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402
from app.voice.base import OutboundCallRequest, OutboundCallResponse, VoiceProvider  # noqa: E402

DEV_HEADERS = {"X-Dev-User-Email": "sales@example.com"}


class _FakeVoiceProvider(VoiceProvider):
    """Test-only stub so pytest does not dial real Twilio numbers."""

    def start_outbound_call(self, request: OutboundCallRequest) -> OutboundCallResponse:
        call_id = f"test-lk-{secrets.token_hex(4)}"
        return OutboundCallResponse("livekit_twilio", call_id, "CALL_QUEUED", False, {"sip_call_id": call_id})


@pytest.fixture(autouse=True)
def reset_db(monkeypatch):
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    monkeypatch.setattr("app.api.calls.get_voice_provider", lambda: _FakeVoiceProvider())
    monkeypatch.setattr("app.api.approvals.get_voice_provider", lambda: _FakeVoiceProvider())
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def create_lead(client: TestClient):
    def _make(phone: str = "9876543210", **overrides) -> dict:
        body = {
            "name": "Rohan Sharma",
            "phone": phone,
            "email": "rohan@example.com",
            "preferred_bhk": "3 BHK",
            "purpose": "SELF_USE",
            "budget": "1 Crore",
            "consent_granted": True,
            "source": "FACEBOOK_AD",
            **overrides,
        }
        return client.post("/api/leads", json=body)

    return _make
