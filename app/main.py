from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.api.routes.event import event
from app.api.routes.webhook import webhook
from app.api.routes.auth import auth
from app.api.routes.notification import notification
from app.api.routes.rule import rule
from app.api.routes.ui import ui


app = FastAPI(title="Incoming Webhook Manager")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth)
app.include_router(webhook)
app.include_router(event)
app.include_router(rule)
app.include_router(notification)
app.include_router(ui)

static_dir = Path("app/static")
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
async def home():
    return RedirectResponse(url="/app")
