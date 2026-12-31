from fastapi import APIRouter

from app.core.property_config import GUARDRAILS, PROPERTY_FACTS, VERIFIED_FAQS

router = APIRouter(prefix="/api/properties", tags=["properties"])


@router.get("/mahima-palm-springs")
def get_mahima_palm_springs():
    return PROPERTY_FACTS


@router.get("/mahima-palm-springs/faqs")
def get_property_faqs():
    return {"project": PROPERTY_FACTS["project_name"], "faqs": VERIFIED_FAQS}


@router.get("/mahima-palm-springs/guardrails")
def get_property_guardrails():
    return {"project": PROPERTY_FACTS["project_name"], "guardrails": GUARDRAILS}
