# PropertyConnect

**Human-in-the-Loop AI-Powered Real Estate Lead Acquisition & Sales Orchestration Platform**  
Built for **Mahima Palm Springs, Jaipur**.

PropertyConnect connects a Facebook-style customer acquisition feed with a **backend-enforced human approval queue**, real-time **Hinglish outbound AI voice calling**, structured **post-call intelligence**, **deterministic lead scoring**, unified **ticket management**, and **Twilio WhatsApp Sandbox** notifications.

> **Non-Negotiable Business Rule:** Every customer enquiry starts in `PENDING_APPROVAL`. No outbound AI call can ever be placed without explicit, authenticated human sales-team approval enforced by the backend state machine.

---

## System Architecture

![PropertyConnect System Architecture](docs/architecture-diagram.svg)

## Application Screenshots

### 1. Customer Facebook-Style Feed (`/`)
![PropertyConnect Facebook Feed](docs/facebook-feed.png)

*Dark-mode social feed replica featuring organic posts leading to the sponsored **Mahima Palm Springs** advertisement (zero links to `/sales`).*

### 2. Enquiry Form (`/enquiry`)
![PropertyConnect Enquiry Form](docs/enquiry-form.png)

*Customer enquiry and site visit request form with explicit contact consent capture.*

### 3. Customer Enquiry Status (`/enquiry-status`)
![PropertyConnect Enquiry Status](docs/enquiry-status.png)

*Public status lookup page protected by reference ID and last 4 phone digits (internal scores and approval metadata are never exposed).*

### 4. Internal Sales Dashboard (`/sales`)
![PropertyConnect Sales Dashboard](docs/sales-dashboard.png)

*Internal `/sales` desk showing 11 real-time KPI cards, the mandatory Pending Approvals Queue, and the unified Initial & Post-Conversation Tickets table (synced via `BroadcastChannel` and 2-second polling).*

### End-to-End Flow
1. Customer discovers the **Mahima Palm Springs** sponsored ad on the dark-mode Facebook feed (`/`), views verified facts (`/property`), and submits an enquiry (`/enquiry`).
2. FastAPI validates consent, normalizes Indian phone numbers (`0XXXXXXXXXX` / `XXXXXXXXXX` → `+91XXXXXXXXXX`), persists the lead as `PENDING_APPROVAL`, and creates **one initial ticket** atomically in **Neon PostgreSQL**.
3. The customer is redirected to `/enquiry-status`, displaying **"Somebody would be contacting you soon."** along with their submitted enquiry details (zero internal fields leaked).
4. An authorized sales representative signs into `/sales` via **Clerk Auth** and reviews the pending enquiry (`BroadcastChannel` instant sync + 2-second live auto-polling).
5. Clicking **Approve AI Call** records the approval audit row, transitions `APPROVED` → `READY_TO_CALL`, dispatches the **`propertyconnect-ananya`** LiveKit worker, waits `2s`, and dials the customer through **Twilio SIP**.
6. **Ananya** conducts a natural Hinglish conversation following an **8-stage flow with strict stop-and-wait pauses**, **13 guardrails**, **16 verified FAQs**, and **4 live backend tools**.
7. On hang-up, the worker posts the transcript to `POST /api/webhooks/voice` (matched by `provider_call_id`, `lead_id`, or `room_name` for zero unmatched drops).
8. Post-call intelligence runs **Groq (`openai/gpt-oss-120b`) → Gemini (`gemini-2.5-flash`) fallback**, validates strict JSON via Pydantic, calculates a **deterministic `HOT` / `WARM` / `COLD` score**, and enriches the **same single ticket** in Neon DB.
9. **Twilio WhatsApp Sandbox** sends two hygiene-checked messages: a customer-safe summary and a sales-team ticket alert.

---

## Technology Stack

| Layer | Technology / Model | Purpose |
| --- | --- | --- |
| **Frontend** | Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS v4, Lucide | Facebook-style customer feed (`/`, `/property`, `/enquiry`, `/enquiry-status`) & CRM dashboard (`/sales`) |
| **Authentication** | Clerk Auth (`@clerk/nextjs` + FastAPI RS256 JWKS verification) | Protects `/sales` and all internal APIs (emails from `ALLOWED_SALES_EMAILS`) |
| **Backend API** | Python 3.13, FastAPI, Pydantic v2, SQLAlchemy 2, FastAPI `BackgroundTasks` | Business rules, HITL state machine, idempotency, webhooks, tools, scoring |
| **Database** | **Neon PostgreSQL** (schema mirrored in `prisma/schema.prisma`, SQLite for isolated pytest) | Stores 8 relational tables (`users`, `leads`, `approvals`, `calls`, `tickets`, `notifications`, `appointments`, `events`) |
| **Voice Server Room** | LiveKit Cloud + `livekit-agents` 1.9.7 + Silero VAD | Real-time audio media room, agent dispatch, turn detection |
| **Outbound Telephony** | Twilio Elastic SIP Trunk (`LIVEKIT_SIP_TRUNK_ID`, `TWILIO_FROM_NUMBER`) | Real PSTN outbound calling bridged into LiveKit |
| **STT (Speech-to-Text)** | Deepgram **`nova-3`** (`language="multi"`, `interim_results=True`, `endpointing_ms=250`) | Fast Hinglish code-switched transcription |
| **TTS (Text-to-Speech)** | **Sarvam AI streaming** (`bulbul:v3`, `shreya`, 16kHz linear PCM) | Low-latency natural Hindi/Hinglish voice (`291.7 ms` warm TTFB) |
| **Live Voice LLM** | Groq **`openai/gpt-oss-20b`** (`preemptive_generation=True`) | Fast conversational turns (`483.9 ms`) |
| **Post-Call Intelligence** | Groq **`openai/gpt-oss-120b`** (primary) → Gemini **`gemini-2.5-flash`** (fallback) | Strict Pydantic-validated JSON extraction |
| **WhatsApp Messaging** | Twilio WhatsApp Sandbox (`whatsapp:+14155238886`) | Customer post-call summary & sales-team alert with retries & DB tracking |
| **Deployment Ready** | `backend/railway.toml` | 24/7 LiveKit worker startup (`python -m app.voice.agent_runner start`) |

---

## Live Voice Latency Benchmarks

Measured against live API keys on real Hinglish audio:

| Stage | Latency | Notes |
| --- | ---: | --- |
| **Murf TTS (replaced)** | `4,390.9 ms` | Non-streaming HTTP + full 777 KB PCM download |
| **Sarvam Streaming (`bulbul:v3`, `shreya`)** | **`291.7 ms` warm TTFB** (`831.5 ms` cold) | **15x faster** warm time-to-first-audio (reused HTTP/TLS client) |
| **Deepgram STT (`nova-3`, `multi`)** | streaming (`250 ms` endpointing) | Word-level interim chunking (`2,267.8 ms` on full REST WAV test) |
| **Groq Live LLM (`openai/gpt-oss-20b`)** | **`483.9 ms`** | `213 ms` faster than `gpt-oss-120b` (`696.7 ms`) |
| **Perceived Turn Pause** | **`~1.0 s`** | Combined with `preemptive_generation=True` & `min_endpointing_delay=0.25` |

---

## Verified Property Facts & Guardrails

Centralized in `backend/app/core/property_config.py` (single source of truth for UI & voice prompt):
- **Project:** Mahima Palm Springs — Premium gated township
- **Location:** Tonk Road, Jaipur · Near Radha Swami Satsang Beas · ~3 km from Chokhi Dhani
- **Configurations:** 3 BHK & 4 BHK spacious flats (`1,705 sq. ft. to 2,619 sq. ft.`)
- **Current quoted rate:** ₹5,500 per sq. ft. *(base quoted rate only — **NOT** an all-inclusive price)*
- **Possession:** January 2027 · **Source:** Facebook advertisement

Guardrails enforced in prompt and backend (13 rules + 16 verified FAQs): never invent amenities or live inventory, never promise discounts or ROI guarantees, never quote all-inclusive totals, escalate unknowns via `request_human_assistance`, and immediately honor opt-outs (`opt_out=True` overrides lead score).

---

## Deterministic Lead Scoring & Messaging Hygiene

**Scoring (Python backend — never inside the LLM):**
- Purchase within 30 days: `+30` · within 90 days: `+20`
- Site visit interest: `+25` · suitable budget: `+20` · clear BHK: `+10`
- Only researching: `-10` · not interested / opt-out: `-50` (hard override)
- **Categories:** `HOT` (70–100) · `WARM` (40–69) · `COLD` (0–39)

**Twilio WhatsApp Sandbox templates (`backend/app/notifications/whatsapp.py`):**
- **Customer summary:** greeting, reference ID, config, requirements, site visit status, next step, pricing disclaimer. *(Never includes lead score, category, or internal notes.)*
- **Sales-team alert:** category, lead/ticket ID, customer contact, source, call status, config, budget, timeline, objections, summary, next action. *(Omits numeric `{lead_score}/100` and `Approved by:` email — both remain strictly internal.)*

---

## Database Schema (8 Tables in Neon PostgreSQL)

Defined identically in `backend/app/models/` and `prisma/schema.prisma`:
- `users` · `leads` (`lead_ref`, `lead_status`, `consent_status`, `opted_out`) · `approvals` · `calls` (unique `provider_call_id`) · `tickets` (unique `lead_id` — 1:1 enriched in place) · `notifications` · `appointments` · `events` (audit log & idempotency keys).

---

## Key API Endpoints

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| `GET` | `/health` | Public | Health & active provider status |
| `GET` | `/api/properties/mahima-palm-springs` | Public | Verified facts (`/faqs`, `/guardrails`) |
| `POST` | `/api/leads` | Public | Creates `PENDING_APPROVAL` lead + 1 initial ticket |
| `GET` | `/api/leads/{lead_ref}/status?phone_last4=XXXX` | Public | Safe customer status + submitted details |
| `GET` | `/api/approvals` | Clerk | Pending approval queue |
| `POST` | `/api/leads/{id}/approve` \| `/reject` \| `/request-information` | Clerk | Human review (`approve` triggers outbound AI call) |
| `GET` | `/api/tickets` \| `/api/tickets/{ref}` \| `PATCH /api/tickets/{ref}` | Clerk | Unified initial + post-call ticket ops |
| `GET` | `/api/dashboard/metrics` | Clerk | 11 KPI counts for `/sales` |
| `POST` | `/api/calls/start` \| `GET /api/calls/{id}` \| `POST /api/calls/{id}/analyze` | Clerk | Call start (guard-enforced), detail & re-analysis |
| `POST` | `/api/webhooks/voice` | Worker | Idempotent call completion webhook (matches `provider_call_id`, `lead_id`, or `room_name`) |
| `POST` | `/api/voice/tools/*` | Worker | `save-lead-details`, `request-callback`, `book-site-visit`, `update-call-outcome`, `request-human-assistance` |

---

## Local Setup & Run (3 Terminals)

1. Copy `.env.example` → `.env.local` (root) and `frontend/.env.example` → `frontend/.env.local`. Fill in Neon, Clerk, LiveKit, Twilio, Deepgram, Sarvam, Groq, and Gemini credentials. *(Never commit `.env.local`.)*
2. Install dependencies:
   ```powershell
   cd D:\sales_agent\backend; python -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   cd D:\sales_agent\frontend; pnpm install
   ```
3. Run all 3 services in separate terminals:
   ```powershell
   # Terminal 1 — FastAPI Backend
   cd D:\sales_agent\backend; .\.venv\Scripts\uvicorn.exe app.main:app --reload

   # Terminal 2 — LiveKit Voice Agent Worker (Ananya)
   cd D:\sales_agent\backend; .\.venv\Scripts\python.exe -m app.voice.agent_runner dev

   # Terminal 3 — Next.js Frontend
   cd D:\sales_agent\frontend; pnpm dev
   ```
4. Open `http://localhost:3000` (customer Facebook feed) and `http://localhost:3000/sales` (Clerk-protected sales dashboard).

> **Jio/Reliance DNS note:** Some ISP routers refuse `*.neon.tech` DNS lookups. If Neon shows *"Couldn't load schemas"*, switch Windows/Chrome DNS to `8.8.8.8` / `1.1.1.1`.

---

## Testing, Traceability & Documentation

- **Backend automated suites:** `cd D:\sales_agent\backend; .\.venv\Scripts\python.exe -m pytest -v` → **19 passed, 0 failed** across all 10 markers (`smoke`, `sanity`, `unit`, `whitebox`, `integration`, `system`, `regression`, `acceptance`, `usability`, `performance`).
- **Frontend check:** `cd D:\sales_agent\frontend; pnpm exec tsc --noEmit` & `pnpm run build` → **exit 0**.
- **Key documents:**
  - [docs/traceability-matrix.md](docs/traceability-matrix.md) — requirements-to-test coverage matrix
  - [docs/voice-agent-prompt.md](docs/voice-agent-prompt.md) — Hinglish script with `Instructions:` after every stage
  - [docs/voice-agent-faqs.txt](docs/voice-agent-faqs.txt) — 16 verified FAQs & 13 guardrails
  - [prisma/schema.prisma](prisma/schema.prisma) — Neon PostgreSQL schema
  - [logs/prompt_transcript.txt](logs/prompt_transcript.txt) — chronological prompt transcript log (ready to zip for hiring-team review)
