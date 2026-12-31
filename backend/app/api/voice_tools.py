from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.tool import (
    BookSiteVisitInput,
    RequestCallbackInput,
    RequestHumanAssistanceInput,
    SaveLeadDetailsInput,
    ToolResult,
    UpdateCallOutcomeInput,
)
from app.voice.tools import (
    handle_book_site_visit,
    handle_request_callback,
    handle_request_human_assistance,
    handle_save_lead_details,
    handle_update_call_outcome,
)

router = APIRouter(prefix="/api/voice/tools", tags=["voice-tools"])


@router.post("/save-lead-details", response_model=ToolResult)
def save_lead_details(payload: SaveLeadDetailsInput, db: Session = Depends(get_db)):
    return handle_save_lead_details(db, payload)


@router.post("/request-callback", response_model=ToolResult)
def request_callback(payload: RequestCallbackInput, db: Session = Depends(get_db)):
    return handle_request_callback(db, payload)


@router.post("/book-site-visit", response_model=ToolResult)
def book_site_visit(payload: BookSiteVisitInput, db: Session = Depends(get_db)):
    return handle_book_site_visit(db, payload)


@router.post("/update-call-outcome", response_model=ToolResult)
def update_call_outcome(payload: UpdateCallOutcomeInput, db: Session = Depends(get_db)):
    return handle_update_call_outcome(db, payload)


@router.post("/request-human-assistance", response_model=ToolResult)
def request_human_assistance(payload: RequestHumanAssistanceInput, db: Session = Depends(get_db)):
    return handle_request_human_assistance(db, payload)
