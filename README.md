# Gmail Conversation Assistant

A local desktop app that fetches your Gmail, maps **profiles** (people) and
**projects** (LLM-inferred topic clusters) from your conversations, and drafts
replies grounded in the thread plus any files you upload for extra context.

- **Shell**: pywebview window over a local FastAPI server (no browser needed)
- **Backend**: Python 3.11+ / FastAPI / Uvicorn
- **LLM**: Google Gemini (`google-generativeai`)
- **Storage**: JSON files under `./data/` (no database)
- **Gmail**: OAuth installed-app flow, scopes for read + draft + send

## Features

1. **Sync inbox** — fetches threads via the Gmail API (incremental after the
   first full sync using `historyId`).
2. **Profiles** — aggregates every participant across your threads (names,
   domains, message counts, first/last seen).
3. **Projects** — Gemini clusters threads into named projects with summaries.
4. **Context uploads** — PDF, txt/md, docx, and images (Gemini vision OCR).
5. **Draft replies** — generates a reply using the full thread, participant
   profiles, the project summary, and any selected context files. Save as a
   Gmail draft or send directly.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 1. Google OAuth client

1. In the Google Cloud Console, enable the Gmail API.
2. Create an **OAuth client ID** of type **Desktop app**.
3. Download the JSON and save it as `credentials.json` at the repo root.

### 2. Gemini API key

Create a `.env` file:

```
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-1.5-flash
```

### 3. Run

```bash
python -m app.main
```

The pywebview window opens on `http://127.0.0.1:8787/`. On first use:

1. Click **Connect Gmail** → browser OAuth consent screen.
2. Click **Sync** → threads, profiles, and projects populate.
3. Open a thread, optionally pick context files, click **Generate draft**.
4. Review the draft, then **Save as draft** (recommended) or **Send**.

To run headless (no window, open in a browser):

```bash
python -m app.main --no-window
```

## HTTP API

| Method | Path                     | Purpose                            |
| ------ | ------------------------ | ---------------------------------- |
| GET    | `/auth/status`           | Is Gmail authorized?               |
| POST   | `/auth/login`            | Run OAuth flow                     |
| POST   | `/sync`                  | Fetch new threads, rebuild indexes |
| GET    | `/threads`               | List thread summaries (filterable) |
| GET    | `/threads/{id}`          | Full thread with messages          |
| GET    | `/profiles`              | All profiles                       |
| GET    | `/projects`              | Projects + thread→project map      |
| POST   | `/projects/regenerate`   | Recluster                          |
| GET    | `/uploads`               | List uploaded context files       |
| POST   | `/uploads`               | Upload a file (multipart)          |
| DELETE | `/uploads/{id}`          | Delete an upload                   |
| POST   | `/responses/draft`       | Generate reply draft               |
| POST   | `/responses/send`        | Save as draft or send              |

## Layout

```
app/                FastAPI backend + domain modules
  routers/          HTTP routers (auth, emails, profiles, projects, uploads, responses)
  main.py           pywebview launcher
ui/                 Static HTML/CSS/JS frontend
data/               JSON stores, token, uploads (gitignored)
```

## Security

- The server binds only to `127.0.0.1`.
- Uploads are capped at 25 MB by default (`MAX_UPLOAD_BYTES`).
- `credentials.json`, `data/token.json`, `.env`, and `data/` are gitignored.
- Review drafts before sending — the LLM can make mistakes.
