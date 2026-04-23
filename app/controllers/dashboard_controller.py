from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse


router = APIRouter(tags=["dashboard"])

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"


@router.get("/dashboard", response_class=FileResponse)
async def get_dashboard() -> FileResponse:
    return FileResponse(STATIC_DIR / "dashboard.html")
