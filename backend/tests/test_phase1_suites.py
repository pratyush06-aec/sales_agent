"""Phase 1 test suites mapped to docs/traceability-matrix.md (10 test types)."""

from pathlib import Path
import time

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.models.lead import Lead
from app.models.user import User
from app.orchestration.state_machine import assert_can_initiate_call, transition_lead
from app.services.lead_service import _normalize_phone
from app.voice.prompt_builder import build_voice_system_prompt
from tests.conftest import DEV_HEADERS


@pytest.mark.smoke
def test_tc_smk_01_health_endpoint(client: TestClient):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["voice_stack"] == "livekit_twilio"


@pytest.mark.sanity
@pytest.mark.acceptance
def test_tc_san_01_acc_01_property_facts_faqs_guardrails(client: TestClient):
    facts = client.get("/api/properties/mahima-palm-springs").json()
    assert facts["project_name"] == "Mahima Palm Springs"
    assert facts["possession"] == "January 2027"
    assert facts["pricing"]["quoted_rate_per_sqft_inr"] == 5500
    assert "NOT a confirmed all-inclusive price" in facts["pricing"]["disclaimer"]
    assert len(client.get("/api/properties/mahima-palm-springs/faqs").json()["faqs"]) == 16
    assert len(client.get("/api/properties/mahima-palm-springs/guardrails").json()["guardrails"]) >= 10


@pytest.mark.unit
@pytest.mark.acceptance
def test_tc_acc_02_hinglish_prompt_structure_and_instructions():
    prompt_doc = (Path(__file__).resolve().parents[2] / "docs" / "voice-agent-prompt.md").read_text(encoding="utf-8")
    for stage in ("Greeting Message", "Introduction and Context Setting", "Permission to Continue", "Main Pitch", "Customer Requirement Discovery", "Objection Handling", "Site Visit Booking", "Conclusion"):
        assert stage in prompt_doc
    assert prompt_doc.count("**Instructions:**") >= 8
    built = build_voice_system_prompt("Amit", "4 BHK")
    assert "Mahima Palm Springs" in built and "January 2027" in built and "4 BHK" in built


@pytest.mark.unit
def test_tc_unt_01_phone_normalization():
    assert _normalize_phone("9876543210") == "+919876543210"
    assert _normalize_phone("09876501234") == "+919876501234"
    assert _normalize_phone("91 98765-43210") == "+919876543210"
    assert _normalize_phone("+919876543210") == "+919876543210"


@pytest.mark.whitebox
def test_tc_wbx_01_invalid_state_transitions_rejected():
    for src, bad_dst in [("PENDING_APPROVAL", "CALL_QUEUED"), ("REJECTED", "READY_TO_CALL"), ("CLOSED", "APPROVED")]:
        lead = Lead(lead_ref="LD-T", user_id=1, lead_status=src)
        with pytest.raises(HTTPException) as exc:
            transition_lead(lead, bad_dst)
        assert exc.value.status_code == 409


@pytest.mark.whitebox
@pytest.mark.acceptance
def test_tc_wbx_02_acc_06_call_guard_all_branches():
    valid_user = User(name="A", phone="+919876543210", role="CUSTOMER")
    bad_cases = [
        (Lead(user=User(name="A", phone="123", role="CUSTOMER"), lead_status="READY_TO_CALL", consent_status="GRANTED"), False, 422),
        (Lead(user=valid_user, lead_status="READY_TO_CALL", consent_status="GRANTED", opted_out=True), False, 403),
        (Lead(user=valid_user, lead_status="REJECTED", consent_status="GRANTED"), False, 403),
        (Lead(user=valid_user, lead_status="READY_TO_CALL", consent_status="DENIED"), False, 403),
        (Lead(user=valid_user, lead_status="PENDING_APPROVAL", consent_status="GRANTED"), False, 403),
        (Lead(user=valid_user, lead_status="READY_TO_CALL", consent_status="GRANTED"), True, 409),
    ]
    for lead, has_active, expected in bad_cases:
        with pytest.raises(HTTPException) as exc:
            assert_can_initiate_call(lead, has_active_call=has_active)
        assert exc.value.status_code == expected
    assert_can_initiate_call(Lead(user=valid_user, lead_status="READY_TO_CALL", consent_status="GRANTED"), False)


@pytest.mark.integration
@pytest.mark.acceptance
@pytest.mark.regression
def test_tc_int_01_reg_01_lead_ticket_atomic_and_duplicate_guard(create_lead):
    r1 = create_lead(phone="9876543210")
    r2 = create_lead(phone="9876543210")
    assert r1.status_code == 201 and r2.status_code == 201
    assert r1.json()["duplicate"] is False and r2.json()["duplicate"] is True
    assert r1.json()["lead_ref"] == r2.json()["lead_ref"]
    assert r1.json()["ticket_ref"] == r2.json()["ticket_ref"]


@pytest.mark.usability
@pytest.mark.acceptance
def test_tc_usa_01_usa_02_public_status_privacy_and_consent_error(client: TestClient, create_lead):
    bad_consent = create_lead(phone="9876500001", consent_granted=False)
    assert bad_consent.status_code == 400
    assert "consent" in bad_consent.json()["detail"].lower()

    created = create_lead(phone="9876543210").json()
    ok = client.get(f"/api/leads/{created['lead_ref']}/status?phone_last4=3210")
    assert ok.status_code == 200
    for forbidden in ("lead_score", "lead_category", "notes", "approvals", "recording_url"):
        assert forbidden not in ok.json()
    assert client.get(f"/api/leads/{created['lead_ref']}/status?phone_last4=9999").status_code == 404


@pytest.mark.integration
@pytest.mark.acceptance
def test_tc_int_02_acc_05_clerk_auth_allowlist(client: TestClient, create_lead):
    create_lead()
    assert client.get("/api/leads/1").status_code == 401
    assert client.get("/api/leads/1", headers={"X-Dev-User-Email": "other@example.com"}).status_code == 403
    assert client.get("/api/leads/1", headers=DEV_HEADERS).status_code == 200


@pytest.mark.system
@pytest.mark.regression
def test_tc_sys_01_reg_02_reg_03_reg_04_approve_call_webhook_lifecycle(client: TestClient, create_lead):
    create_lead(phone="9876543211")
    # Unapproved call blocked
    assert client.post("/api/calls/start", json={"lead_id": 1}, headers=DEV_HEADERS).status_code == 403
    # Approve -> READY_TO_CALL -> auto-queues outbound call via BackgroundTasks
    assert client.post("/api/leads/1/approve", json={"notes": "ok"}, headers=DEV_HEADERS).json()["lead_status"] == "READY_TO_CALL"
    # Duplicate active call blocked (409)
    assert client.post("/api/calls/start", json={"lead_id": 1}, headers=DEV_HEADERS).status_code == 409
    exec_id = client.get("/api/calls/1", headers=DEV_HEADERS).json()["provider_call_id"]
    # Failed/no-answer call never marked CALL_COMPLETED
    f = client.post("/api/webhooks/voice", json={"provider_call_id": exec_id, "status": "no-answer"})
    assert f.status_code == 200 and f.json()["call_status"] == "CALL_FAILED"
    # Duplicate webhook safely ignored
    dup = client.post("/api/webhooks/voice", json={"provider_call_id": exec_id, "status": "no-answer"})
    assert dup.status_code == 200 and dup.json()["duplicate"] is True


@pytest.mark.integration
@pytest.mark.system
@pytest.mark.regression
@pytest.mark.acceptance
def test_tc_int_03_sys_02_reg_05_all_voice_tools_and_opt_out(client: TestClient, create_lead):
    create_lead(phone="9876543212")
    create_lead(phone="9876543213")
    assert client.post("/api/voice/tools/save-lead-details", json={"lead_id": 1, "customer_intent": "PURCHASE", "configuration": "4 BHK", "budget": "1.3 Crore", "purchase_timeline": "WITHIN_30_DAYS", "site_visit_interest": True, "objections": ["Charges clarity"]}).json()["success"] is True
    assert client.post("/api/voice/tools/request-callback", json={"lead_id": 1, "preferred_callback_time": "Tomorrow 5 PM", "reason": "Cost sheet"}).json()["success"] is True
    booked = client.post("/api/voice/tools/book-site-visit", json={"lead_id": 1, "preferred_date": "2027-01-10", "preferred_time": "11:00", "customer_name": "Rohan Sharma"}).json()
    assert booked["success"] is True and booked["data"]["appointment_status"] == "CONFIRMED"
    # Second lead requesting same already-booked slot fails cleanly
    assert client.post("/api/voice/tools/book-site-visit", json={"lead_id": 2, "preferred_date": "2027-01-10", "preferred_time": "11:00", "customer_name": "Other Visitor"}).json()["success"] is False
    assert client.post("/api/voice/tools/request-human-assistance", json={"lead_id": 1, "reason": "Asked for RERA copy"}).json()["success"] is True
    opt = client.post("/api/voice/tools/update-call-outcome", json={"lead_id": 1, "outcome": "NOT_INTERESTED", "opt_out": True}).json()
    assert opt["data"]["opted_out"] is True
    assert client.post("/api/calls/start", json={"lead_id": 1}, headers=DEV_HEADERS).status_code == 403


@pytest.mark.performance
def test_tc_prf_01_local_endpoint_latency_budget(client: TestClient, create_lead):
    for method, path, kwargs in [
        ("get", "/health", {}),
        ("get", "/api/properties/mahima-palm-springs", {}),
        ("post", "/api/leads", {"json": {"name": "Perf User", "phone": "9999988888", "consent_granted": True}}),
    ]:
        t0 = time.perf_counter()
        r = getattr(client, method)(path, **kwargs)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        assert r.status_code in (200, 201)
        assert elapsed_ms < 250, f"{path} took {elapsed_ms:.1f}ms (>250ms budget)"
