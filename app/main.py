from pathlib import Path
import logging

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.controllers import (
    conversation_controller,
    dashboard_controller,
    lead_controller,
    voice_controller,
)
from app.core.config import get_settings


settings = get_settings()
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Phase 1 MVP for AI-driven outbound voice onboarding calls.",
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

app.include_router(lead_controller.router)
app.include_router(voice_controller.router)
app.include_router(conversation_controller.router)
app.include_router(dashboard_controller.router)


@app.get("/", tags=["root"])
async def root() -> dict[str, str]:
    return {
        "message": "AI Voice Onboarding Agent is running.",
        "dashboard": "/dashboard",
        "docs": "/docs",
    }


@app.get("/health", tags=["health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok", "environment": settings.app_env}
