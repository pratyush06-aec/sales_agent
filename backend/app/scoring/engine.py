"""Deterministic configurable lead scoring engine (LLM extracts signals; backend scores)."""

DEFAULT_WEIGHTS = {
    "WITHIN_30_DAYS": 30,
    "WITHIN_90_DAYS": 20,
    "SITE_VISIT_INTEREST": 25,
    "SUITABLE_BUDGET": 20,
    "CLEAR_CONFIGURATION": 10,
    "RESEARCHING": -10,
    "NOT_INTERESTED": -50,
}


def score_lead(
    *,
    customer_intent: str | None,
    configuration: str | None,
    budget: str | None,
    purchase_timeline: str | None,
    site_visit_interest: bool | None,
    opted_out: bool = False,
    weights: dict[str, int] | None = None,
) -> tuple[int, str, str]:
    """Returns (score 0..100, category HOT|WARM|COLD, recommended_next_action)."""
    w = weights or DEFAULT_WEIGHTS
    raw = 0
    tl = (purchase_timeline or "").upper()
    intent = (customer_intent or "").upper()

    if tl == "WITHIN_30_DAYS":
        raw += w["WITHIN_30_DAYS"]
    elif tl == "WITHIN_90_DAYS":
        raw += w["WITHIN_90_DAYS"]
    elif tl == "RESEARCHING" or intent == "RESEARCHING":
        raw += w["RESEARCHING"]

    if site_visit_interest:
        raw += w["SITE_VISIT_INTEREST"]
    if budget and budget.upper() != "UNKNOWN":
        raw += w["SUITABLE_BUDGET"]
    if configuration and configuration.upper() != "UNKNOWN":
        raw += w["CLEAR_CONFIGURATION"]
    if intent == "NOT_INTERESTED" or opted_out:
        raw += w["NOT_INTERESTED"]

    score = max(0, min(100, raw))
    if opted_out or intent == "NOT_INTERESTED":
        return score, "COLD", "Respect preferences — do not call again"
    if score >= 70:
        return score, "HOT", "Prioritised sales follow-up"
    if score >= 40:
        return score, "WARM", "Additional information and follow-up"
    return score, "COLD", "Respect preferences and nurture policy"
