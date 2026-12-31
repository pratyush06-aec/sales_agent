from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import approvals, calls, leads, properties, sales_ops, voice_tools, webhooks
from app.core.config import get_settings
from app.core.database import engine
from app.models import Base

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.is_sqlite:
        Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(properties.router)
app.include_router(leads.router)
app.include_router(approvals.router)
app.include_router(calls.router)
app.include_router(sales_ops.router)
app.include_router(webhooks.router)
app.include_router(voice_tools.router)


@app.get("/health", tags=["health"])
def health_check():
    return {
        "status": "ok",
        "service": settings.app_name,
        "voice_stack": "livekit_twilio",
        "database_backend": "sqlite" if settings.is_sqlite else "postgresql",
        "whatsapp_provider": "twilio",
    }
