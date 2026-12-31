"""Phase 2 API tests: ticket views, filters, patching, approvals queue, dashboard metrics, re-analysis & worker config."""

import json
import pytest
from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.models.call import Call
from app.voice.livekit_worker import build_worker_runtime_config
from tests.conftest import DEV_HEADERS


@pytest.mark.unit
@pytest.mark.sanity
def test_tc_p2_worker_runtime_uses_latest_models():
    cfg = build_worker_runtime_config("Priya", "3 BHK")
    assert cfg["stt"]["model"] == "nova-3-general"
    assert cfg["tts"]["provider"] == "sarvam" and cfg["tts"]["streaming"] is True
    assert cfg["tts"]["model"] == "bulbul:v3" and cfg["tts"]["speaker"] == "shreya"
    assert cfg["llm_primary"]["model"] == "openai/gpt-oss-120b"
    assert cfg["llm_fallback"]["model"] == "gemini-3.8-flash"
    assert "Mahima Palm Springs" in cfg["system_prompt"]


@pytest.mark.integration
@pytest.mark.system
@pytest.mark.acceptance
def test_tc_p2_sales_ops_tickets_metrics_and_reanalyze(client: TestClient, create_lead, monkeypatch):
    # Auth required on all sales ops endpoints
    for path in ("/api/tickets", "/api/approvals", "/api/leads", "/api/appointments", "/api/dashboard/metrics"):
        assert client.get(path).status_code == 401

    created = create_lead(phone="9876501234").json()
    ticket_ref = created["ticket_ref"]

    # Pending approval queue lists the newly raised ticket
    q = client.get("/api/approvals", headers=DEV_HEADERS).json()
    assert q["count"] == 1 and q["items"][0]["ticket_ref"] == ticket_ref

    # Initial metrics
    m0 = client.get("/api/dashboard/metrics", headers=DEV_HEADERS).json()
    assert m0["total_leads"] == 1 and m0["pending_approvals"] == 1

    # Approve auto-triggers outbound call; attach raw transcript & retry analyze via Groq mock
    client.post("/api/leads/1/approve", json={"notes": "Approved for AI call"}, headers=DEV_HEADERS)
    call_id = client.get("/api/calls/1", headers=DEV_HEADERS).json()["id"]

    db = SessionLocal()
    try:
        call = db.get(Call, call_id)
        call.transcript = "Customer wants 3 BHK, 1 Crore budget, visit this Sunday."
        call.call_status = "CALL_COMPLETED"
        db.commit()
    finally:
        db.close()

    monkeypatch.setattr(
        "app.intelligence.extractor._call_groq",
        lambda *_: json.dumps({
            "lead_id": created["lead_ref"],
            "customer_intent": "PURCHASE",
            "configuration": "3 BHK",
            "budget": "1 Crore",
            "purchase_timeline": "WITHIN_30_DAYS",
            "site_visit_interest": True,
            "key_objections": ["Asked about additional charges"],
            "call_summary": "Ready 3 BHK buyer requesting site visit.",
            "recommended_action": "SALES_TEAM_FOLLOW_UP",
        }),
    )

    ana = client.post(f"/api/calls/{call_id}/analyze?notify=false", headers=DEV_HEADERS)
    assert ana.status_code == 200 and ana.json()["category"] == "HOT" and ana.json()["score"] == 85

    # Ticket view exposes both initial + post-call enriched fields
    t = client.get(f"/api/tickets/{ticket_ref}", headers=DEV_HEADERS).json()
    assert t["lead_category"] == "HOT" and t["lead_score"] == 85
    assert t["approved_by"] == "sales@example.com"
    assert "Ready 3 BHK buyer" in t["summary"]

    # Patch assignment & status
    patched = client.patch(
        f"/api/tickets/{ticket_ref}",
        json={"assigned_to": "sales@example.com", "ticket_status": "HUMAN_FOLLOW_UP"},
        headers=DEV_HEADERS,
    ).json()
    assert patched["assigned_to"] == "sales@example.com"
    assert patched["ticket_status"] == "HUMAN_FOLLOW_UP"

    # Filtered list & final metrics
    hot = client.get("/api/tickets?category=HOT&q=Rohan", headers=DEV_HEADERS).json()
    assert hot["count"] == 1
    m1 = client.get("/api/dashboard/metrics", headers=DEV_HEADERS).json()
    assert m1["hot_leads"] == 1 and m1["calls_completed"] == 1 and m1["pending_approvals"] == 0
