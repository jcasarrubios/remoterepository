import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
EMAILS_DIR = DATA_DIR / "emails"
UPLOADS_DIR = DATA_DIR / "uploads"

TOKEN_PATH = DATA_DIR / "token.json"
CREDENTIALS_PATH = BASE_DIR / "credentials.json"
THREADS_PATH = EMAILS_DIR / "threads.json"
SYNC_STATE_PATH = EMAILS_DIR / "sync_state.json"
PROFILES_PATH = DATA_DIR / "profiles.json"
PROJECTS_PATH = DATA_DIR / "projects.json"
UPLOADS_INDEX_PATH = DATA_DIR / "uploads.json"

GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
]

OAUTH_REDIRECT_PORT = int(os.getenv("OAUTH_REDIRECT_PORT", "8765"))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
GEMINI_VISION_MODEL = os.getenv("GEMINI_VISION_MODEL", "gemini-1.5-flash")

MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(25 * 1024 * 1024)))

SERVER_HOST = os.getenv("SERVER_HOST", "127.0.0.1")
SERVER_PORT = int(os.getenv("SERVER_PORT", "8787"))


def ensure_dirs() -> None:
    for path in (DATA_DIR, EMAILS_DIR, UPLOADS_DIR):
        path.mkdir(parents=True, exist_ok=True)
