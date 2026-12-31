"""Phase 6 — Full end-to-end PropertyConnect workflow verification."""

import json
import pytest
from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.models.ticket import Ticket
from app.notifications.whatsapp import SendResult
from tests.conftest import DEV_HEADERS


@pytest.mark.system
@pytest.mark.acceptance
@pytest.mark.regression
def test_tc_p6_full_16_step_propertyconnect_lifecycle(client: TestClient, create_lead, monkeypatch):
    # 1. Customer submits enquiry from Facebook ad
    created = create_lead(phone="9876501234", preferred_bhk="3 BHK", budget="1 Crore").json()
    lead_ref, ticket_ref = created["lead_ref"], created["ticket_ref"]

    # 2. Safe public status exposes customer-submitted details + neutral message, zero internal fields
    pub = client.get(f"/api/leads/{lead_ref}/status?phone_last4=1234").json()
    assert "lead_score" not in pub and "lead_category" not in pub
    assert "Somebody would be contacting you soon" in pub["status_label"]
    assert pub["budget"] == "1 Crore" and pub["purpose"] == "SELF_USE"

    # 3. Calling before approval is strictly blocked
    assert client.post("/api/calls/start", json={"lead_id": 1}, headers=DEV_HEADERS).status_code == 403

    # 4. Unauthorized user cannot approve
    assert client.post("/api/leads/1/approve", json={"notes": "nope"}, headers={"X-Dev-User-Email": "x@y.com"}).status_code == 403

    # 5. Authorized sales rep approves -> READY_TO_CALL -> auto-queues outbound call
    assert client.post("/api/leads/1/approve", json={"notes": "Verified enquiry"}, headers=DEV_HEADERS).json()["lead_status"] == "READY_TO_CALL"

    # 6. Auto-queued call exists; duplicate active call blocked (409)
    call = client.get("/api/calls/1", headers=DEV_HEADERS).json()
    assert client.post("/api/calls/start", json={"lead_id": 1}, headers=DEV_HEADERS).status_code == 409

    # 7. Voice tools execute during call
    assert client.post("/api/voice/tools/save-lead-details", json={"lead_id": 1, "customer_intent": "PURCHASE", "configuration": "3 BHK", "budget": "1 Crore", "purchase_timeline": "WITHIN_30_DAYS", "site_visit_interest": True, "objections": ["Need additional charges breakup"]}).json()["success"] is True
    sv = client.post("/api/voice/tools/book-site-visit", json={"lead_id": 1, "preferred_date": "2027-01-15", "preferred_time": "11:00", "customer_name": "Rohan Sharma"}).json()
    assert sv["success"] is True and sv["data"]["appointment_status"] == "CONFIRMED"

    # 8. Capture WhatsApp sends (Twilio Sandbox) & mock Groq -> Gemini fallback
    sent: list[tuple[str, str]] = []
    monkeypatch.setenv("SALES_TEAM_WHATSAPP_NUMBER", "919876501234")
    from app.core.config import get_settings
    get_settings.cache_clear()
    monkeypatch.setattr("app.notifications.whatsapp.send_whatsapp_message", lambda phone, body, max_attempts=2: (sent.append((phone, body)) or (SendResult(True, "twilio", message_id="SM-P6"), 1)))
    monkeypatch.setattr("app.intelligence.extractor._call_groq", lambda *_: (_ for _ in ()).throw(RuntimeError("groq timeout")))
    monkeypatch.setattr(
        "app.intelligence.extractor._call_gemini",
        lambda *_: json.dumps({
            "lead_id": lead_ref,
            "customer_intent": "PURCHASE",
            "configuration": "3 BHK",
            "budget": "1 Crore",
            "purchase_timeline": "WITHIN_30_DAYS",
            "site_visit_interest": True,
            "key_objections": ["Need additional charges breakup"],
            "call_summary": "High-intent 3 BHK buyer booking site visit.",
            "recommended_action": "SALES_TEAM_FOLLOW_UP",
        }),
    )

    # 9. Voice completion webhook triggers post-call intelligence + scoring + WhatsApp
    wh = client.post(
        "/api/webhooks/voice",
        json={
            "provider_call_id": call["provider_call_id"],
            "status": "completed",
            "duration": 112,
            "transcript": "Hinglish transcript for 3 BHK purchase and site visit.",
            "recording_url": "https://example.com/rec-p6.mp3",
        },
    )
    assert wh.status_code == 200 and wh.json()["call_status"] == "CALL_COMPLETED"

    # 10. Exactly 1 ticket exists (enriched in place, never duplicated)
    db = SessionLocal()
    try:
        assert db.query(Ticket).count() == 1
    finally:
        db.close()

    # 11. Both WhatsApp messages sent with strict content hygiene
    assert len(sent) == 2
    cust_text, sales_text = sent[0][1], sent[1][1]
    assert "HOT" not in cust_text and "85/100" not in cust_text
    assert "HOT" in sales_text and "85/100" not in sales_text and "Approved by:" not in sales_text

    # 12. Dashboard metrics & ticket detail reflect full lifecycle
    t = client.get(f"/api/tickets/{ticket_ref}", headers=DEV_HEADERS).json()
    assert t["lead_category"] == "HOT" and t["lead_score"] == 85 and t["recording_url"] == "https://example.com/rec-p6.mp3"
    m = client.get("/api/dashboard/metrics", headers=DEV_HEADERS).json()
    assert m["total_leads"] == 1 and m["hot_leads"] == 1 and m["calls_completed"] == 1 and m["site_visits_booked"] == 1

    # 13. Sales rep closes completed ticket
    closed = client.patch(f"/api/tickets/{ticket_ref}", json={"ticket_status": "CLOSED", "assigned_to": "sales@example.com"}, headers=DEV_HEADERS).json()
    assert closed["ticket_status"] == "CLOSED"
    get_settings.cache_clear()
