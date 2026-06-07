from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse


ui = APIRouter(tags=["ui"])

BASE_DIR = Path(__file__).resolve().parents[2]
INDEX_FILE = BASE_DIR / "static" / "index.html"


@ui.get("/app")
async def app_ui():
    return FileResponse(INDEX_FILE)
