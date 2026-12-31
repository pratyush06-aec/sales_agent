# PropertyConnect — Requirements Traceability Matrix (RTM)

Updated after every phase. Statuses: `PASS`, `FAIL`, `PLANNED`.

| Req ID | Functionality / Rule | Phase | Test Suite / ID | Test Types | Status |
| --- | --- | --- | --- | --- | --- |
| REQ-01 | API boots & `/health` reports active providers | P1 | `TC-SMK-01` | smoke | PASS |
| REQ-02 | Verified Mahima Palm Springs facts, 13 guardrails, 16 FAQs | P1 | `TC-SAN-01`, `TC-ACC-01` | sanity, acceptance | PASS |
| REQ-03 | Hinglish prompt has `Instructions:` after every scripted stage | P1 | `TC-ACC-02` | acceptance, unit | PASS |
| REQ-04 | Phone normalization & lead ref/ticket ref generation | P1 | `TC-UNT-01` | unit | PASS |
| REQ-05 | Enquiry creates `PENDING_APPROVAL` + exactly 1 ticket | P1 | `TC-INT-01`, `TC-ACC-03` | integration, acceptance | PASS |
| REQ-06 | Duplicate enquiry within 24h returns existing lead/ticket | P1 | `TC-REG-01` | regression, integration | PASS |
| REQ-07 | Public status hides internal score/category/notes & checks `phone_last4` | P1 | `TC-USA-01`, `TC-ACC-04` | usability, acceptance | PASS |
| REQ-08 | Consent required (`consent_granted=false` rejected with clear error) | P1 | `TC-USA-02` | usability, acceptance | PASS |
| REQ-09 | Clerk auth allowlist blocks unauth (`401`) & non-allowlisted (`403`) | P1 | `TC-INT-02`, `TC-ACC-05` | integration, acceptance | PASS |
| REQ-10 | All invalid state transitions raise `409` (white-box branch matrix) | P1 | `TC-WBX-01` | whitebox, unit | PASS |
| REQ-11 | Calling unapproved / rejected / opted-out lead blocked (`403`) | P1 | `TC-WBX-02`, `TC-ACC-06` | whitebox, acceptance | PASS |
| REQ-12 | Approved lead triggers LiveKit+Twilio call; duplicate active call blocked | P1 | `TC-SYS-01`, `TC-REG-02` | system, regression | PASS |
| REQ-13 | Voice webhook idempotent deduplication | P1 | `TC-REG-03`, `TC-SYS-01` | regression, system | PASS |
| REQ-14 | Failed/no-answer call never marked `CALL_COMPLETED` | P1 | `TC-REG-04` | regression, whitebox | PASS |
| REQ-15 | 5 validated voice tools + DB calendar slot check + audit events | P1 | `TC-INT-03`, `TC-SYS-02` | integration, system | PASS |
| REQ-16 | Opt-out via `update_call_outcome` blocks future automated calls | P1 | `TC-REG-05`, `TC-ACC-07` | regression, acceptance | PASS |
| REQ-17 | Core API endpoints respond within local latency budget (<250ms) | P1 | `TC-PRF-01` | performance | PASS |
| REQ-18 | Post-call intelligence (Groq primary + Gemini fallback, preserves transcript) | P2 | `TC-P2-*` | unit, integration, regression | PASS |
| REQ-19 | Deterministic lead scoring (`HOT`/`WARM`/`COLD`) + opt-out override | P2 | `TC-P2-*` | unit, whitebox, acceptance | PASS |
| REQ-19b | LiveKit worker runtime config (`nova-3-general`, Sarvam streaming `bulbul:v3`, `gpt-oss-120b`, `gemini-2.5-flash`) | P2 | `TC-P2-WORKER` | unit, sanity | PASS |
| REQ-19c | Protected sales ops APIs (`tickets`, `approvals`, `leads`, `appointments`, `metrics`, `analyze`) | P2 | `TC-P2-API` | integration, system, acceptance | PASS |
| REQ-20 | WhatsApp notifications (Twilio Sandbox) + failure isolation | P3 | `TC-P2-P3-*` | integration, system, usability, regression | PASS |
| REQ-21 | Clerk-protected `/sales` dashboard (initial + final ticket context) | P4 | `TC-P4-BUILD` | system, usability, acceptance | PASS |
| REQ-22 | Customer Facebook feed (`/`), `/property`, `/enquiry`, `/enquiry-status` | P5 | `TC-P5-BUILD` | system, usability, performance | PASS |
| REQ-23 | Full 16-step E2E workflow verified (`test_phase6_e2e.py`); live Twilio SIP call pending public tunnel | P6 | `TC-P6-E2E` | system, acceptance, regression | PASS (automated) |

## Running Suites
```powershell
cd D:\sales_agent\backend
.\.venv\Scripts\python.exe -m pytest -v                  # full suite
.\.venv\Scripts\python.exe -m pytest -m smoke -v         # smoke only
.\.venv\Scripts\python.exe -m pytest -m whitebox -v      # white-box only
.\.venv\Scripts\python.exe -m pytest -m "regression or acceptance" -v
```
