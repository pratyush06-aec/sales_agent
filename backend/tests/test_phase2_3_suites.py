"""Phase 2 (Groq->Gemini intelligence + deterministic scoring) & Phase 3 (Twilio WhatsApp Sandbox) tests."""

import json
import pytest
from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.intelligence.extractor import extract_call_intelligence
from app.intelligence.pipeline import process_completed_call
from app.models.call import Call
from app.models.lead import Lead
from app.models.notification import Notification
from app.notifications.whatsapp import build_customer_summary, build_sales_alert, send_whatsapp_message
from app.scoring.engine import score_lead
from tests.conftest import DEV_HEADERS


@pytest.mark.unit
@pytest.mark.whitebox
@pytest.mark.acceptance
def test_tc_p2_scoring_categories_and_opt_out_override():
    s_hot, c_hot, a_hot = score_lead(
        customer_intent="PURCHASE", configuration="3 BHK", budget="1 Crore",
        purchase_timeline="WITHIN_30_DAYS", site_visit_interest=True,
    )
    assert s_hot == 85 and c_hot == "HOT" and "Prioritised" in a_hot

    s_warm, c_warm, _ = score_lead(
        customer_intent="PURCHASE", configuration="3 BHK", budget="90 Lakh",
        purchase_timeline="WITHIN_90_DAYS", site_visit_interest=False,
    )
    assert s_warm == 50 and c_warm == "WARM"

    s_cold, c_cold, _ = score_lead(
        customer_intent="RESEARCHING", configuration=None, budget=None,
        purchase_timeline="RESEARCHING", site_visit_interest=False,
    )
    assert s_cold == 0 and c_cold == "COLD"

    # Opt-out overrides numerical signals
    _, c_opt, a_opt = score_lead(
        customer_intent="PURCHASE", configuration="4 BHK", budget="1.5 Crore",
        purchase_timeline="WITHIN_30_DAYS", site_visit_interest=True, opted_out=True,
    )
    assert c_opt == "COLD" and "do not call" in a_opt.lower()


@pytest.mark.integration
@pytest.mark.regression
def test_tc_p2_groq_failure_falls_back_to_gemini(monkeypatch):
    monkeypatch.setattr("app.intelligence.extractor._call_groq", lambda *_: (_ for _ in ()).throw(RuntimeError("groq down")))
    monkeypatch.setattr(
        "app.intelligence.extractor._call_gemini",
        lambda *_: json.dumps({
            "lead_id": "LD-1",
            "customer_intent": "PURCHASE",
            "configuration": "3 BHK",
            "budget": "1 Crore",
            "purchase_timeline": "WITHIN_30_DAYS",
            "site_visit_interest": True,
            "key_objections": ["Additional charges"],
            "call_summary": "Interested in 3 BHK with visit.",
            "recommended_action": "SALES_TEAM_FOLLOW_UP",
        }),
    )
    model, provider, err = extract_call_intelligence("sample transcript", "LD-1")
    assert err is None and provider == "gemini" and model is not None
    assert model.configuration == "3 BHK" and model.site_visit_interest is True


@pytest.mark.integration
@pytest.mark.regression
def test_tc_p2_malformed_llm_preserves_transcript_analysis_pending(client: TestClient, create_lead, monkeypatch):
    create_lead(phone="9876501234")
    client.post("/api/leads/1/approve", json={"notes": "ok"}, headers=DEV_HEADERS)
    call_data = client.get("/api/calls/1", headers=DEV_HEADERS).json()

    monkeypatch.setattr("app.intelligence.extractor._call_groq", lambda *_: "NOT JSON")
    monkeypatch.setattr("app.intelligence.extractor._call_gemini", lambda *_: "{bad json")

    db = SessionLocal()
    try:
        call = db.get(Call, call_data["id"])
        call.transcript = "Important raw transcript"
        db.commit()
        res = process_completed_call(db, call, notify=False)
        assert res["status"] == "ANALYSIS_PENDING"
        db.refresh(call)
        assert call.transcript == "Important raw transcript"
        assert call.lead.lead_status == "ANALYSIS_PENDING"
    finally:
        db.close()


@pytest.mark.integration
@pytest.mark.system
@pytest.mark.regression
@pytest.mark.usability
def test_tc_p2_p3_ticket_enriched_and_whatsapp_isolation(client: TestClient, create_lead, monkeypatch):
    monkeypatch.setenv("SALES_TEAM_WHATSAPP_NUMBER", "919876501234")
    from app.core.config import get_settings
    get_settings.cache_clear()

    sent_calls = []

    def _fake_send(to_phone: str, body: str, max_attempts: int = 2):
        from app.notifications.whatsapp import SendResult
        sent_calls.append((to_phone, body))
        return SendResult(True, "twilio", message_id="SM-TEST-1"), 1

    monkeypatch.setattr("app.notifications.whatsapp.send_whatsapp_message", _fake_send)

    create_lead(phone="9876501234")
    client.post("/api/leads/1/approve", json={"notes": "Approved"}, headers=DEV_HEADERS)
    call_data = client.get("/api/calls/1", headers=DEV_HEADERS).json()

    db = SessionLocal()
    try:
        call = db.get(Call, call_data["id"])
        call.transcript = "Customer wants 3 BHK, 1 Crore budget, visit this weekend."
        db.commit()
        res = process_completed_call(
            db, call,
            pre_extracted={
                "customer_intent": "PURCHASE", "configuration": "3 BHK", "budget": "1 Crore",
                "purchase_timeline": "WITHIN_30_DAYS", "site_visit_interest": True,
                "key_objections": ["Additional charges clarity"],
                "call_summary": "Strong buyer for 3 BHK.", "recommended_action": "FOLLOW_UP",
            },
            notify=True,
        )
        assert res["status"] == "QUALIFIED" and res["category"] == "HOT" and res["score"] == 85
        assert len(sent_calls) == 2
        cust_msg = build_customer_summary(call.lead, call.lead.ticket)
        sales_msg = build_sales_alert(call.lead, call.lead.ticket)
        assert "85/100" not in cust_msg and "HOT" not in cust_msg
        assert "HOT" in sales_msg and "85/100" not in sales_msg and "Approved by:" not in sales_msg
        assert db.query(Notification).count() == 2

        # Verify WhatsApp failure never breaks ticket state
        monkeypatch.setattr("app.notifications.whatsapp._send_twilio_whatsapp", lambda *_: (_ for _ in ()).throw(RuntimeError("boom")) if False else send_whatsapp_message.__globals__["SendResult"](False, "twilio", error="Network down"))
        res2 = process_completed_call(db, call, pre_extracted={
            "customer_intent": "PURCHASE", "configuration": "3 BHK", "budget": "1 Crore",
            "purchase_timeline": "WITHIN_30_DAYS", "site_visit_interest": True,
            "key_objections": [], "call_summary": "Strong buyer.", "recommended_action": "FOLLOW_UP",
        }, notify=True)
        assert res2["status"] == "QUALIFIED"
        assert db.get(Lead, 1).ticket.lead_category == "HOT"
    finally:
        db.close()
        get_settings.cache_clear()
