"""Post-call intelligence extraction: Groq (primary) -> Gemini (fallback), Pydantic-validated."""

import json
import httpx
from pydantic import BaseModel, Field, ValidationError

from app.core.config import get_settings


class ExtractedLeadIntelligence(BaseModel):
    lead_id: str | int
    customer_intent: str = "UNKNOWN"
    configuration: str | None = None
    budget: str | None = None
    purchase_timeline: str = "UNKNOWN"
    site_visit_interest: bool | None = None
    key_objections: list[str] = Field(default_factory=list)
    call_summary: str = "UNKNOWN"
    recommended_action: str = "SALES_TEAM_FOLLOW_UP"


_SYSTEM_PROMPT = (
    "Extract structured real-estate call intelligence as strict JSON ONLY. "
    "Use null or 'UNKNOWN' for missing facts; never invent customer responses. "
    "Keys: lead_id, customer_intent, configuration, budget, purchase_timeline "
    "(WITHIN_30_DAYS|WITHIN_90_DAYS|RESEARCHING|UNKNOWN), site_visit_interest (bool|null), "
    "key_objections (string[]), call_summary (string), recommended_action (string)."
)


def _strip_json_fences(text: str) -> str:
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    return t


def _call_groq(transcript: str, lead_ref: str) -> str:
    s = get_settings()
    if not s.groq_api_key:
        raise RuntimeError("GROQ_API_KEY not configured")
    resp = httpx.post(
        f"{s.groq_api_base_url.rstrip('/')}/chat/completions",
        headers={"Authorization": f"Bearer {s.groq_api_key}", "Content-Type": "application/json"},
        json={
            "model": s.groq_model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": f"lead_id: {lead_ref}\n\nTranscript:\n{transcript}"},
            ],
        },
        timeout=20.0,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def _call_gemini(transcript: str, lead_ref: str) -> str:
    s = get_settings()
    if not s.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY not configured")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{s.gemini_model}:generateContent?key={s.gemini_api_key}"
    resp = httpx.post(
        url,
        json={
            "contents": [{"parts": [{"text": f"{_SYSTEM_PROMPT}\n\nlead_id: {lead_ref}\n\nTranscript:\n{transcript}"}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0},
        },
        timeout=20.0,
    )
    resp.raise_for_status()
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]


def extract_call_intelligence(transcript: str, lead_ref: str) -> tuple[ExtractedLeadIntelligence | None, str, str | None]:
    """Tries Groq first, then Gemini fallback. Returns (validated_model|None, provider_used, error|None)."""
    errors: list[str] = []
    for name, fn in (("groq", _call_groq), ("gemini", _call_gemini)):
        try:
            raw = fn(transcript, lead_ref)
            data = json.loads(_strip_json_fences(raw))
            data.setdefault("lead_id", lead_ref)
            return ExtractedLeadIntelligence.model_validate(data), name, None
        except (RuntimeError, httpx.HTTPError, json.JSONDecodeError, KeyError, IndexError, ValidationError) as exc:
            msg = str(exc).split("?key=")[0]
            errors.append(f"{name}: {msg}")
    return None, "none", "; ".join(errors)
