from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .routers import auth, emails, profiles, projects, responses, uploads

config.ensure_dirs()

app = FastAPI(title="Gmail Conversation Assistant", version="0.1.0")

app.include_router(auth.router)
app.include_router(emails.router)
app.include_router(profiles.router)
app.include_router(projects.router)
app.include_router(uploads.router)
app.include_router(responses.router)


UI_DIR = Path(__file__).resolve().parent.parent / "ui"


@app.get("/")
def index():
    return FileResponse(UI_DIR / "index.html")


@app.get("/health")
def health():
    return {"ok": True}


if UI_DIR.exists():
    app.mount("/ui", StaticFiles(directory=str(UI_DIR)), name="ui")
