from __future__ import annotations

import base64
import email.utils as eut
from email.mime.text import MIMEText
from typing import Any, Iterable

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from . import config


def _load_creds() -> Credentials | None:
    if not config.TOKEN_PATH.exists():
        return None
    return Credentials.from_authorized_user_file(str(config.TOKEN_PATH), config.GMAIL_SCOPES)


def _save_creds(creds: Credentials) -> None:
    config.ensure_dirs()
    config.TOKEN_PATH.write_text(creds.to_json())


def is_authorized() -> bool:
    creds = _load_creds()
    return bool(creds and (creds.valid or creds.refresh_token))


def authorize() -> Credentials:
    creds = _load_creds()
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        _save_creds(creds)
        return creds
    if not config.CREDENTIALS_PATH.exists():
        raise RuntimeError(
            f"Missing {config.CREDENTIALS_PATH}. Download OAuth client credentials from "
            "Google Cloud Console and save as credentials.json."
        )
    flow = InstalledAppFlow.from_client_secrets_file(
        str(config.CREDENTIALS_PATH), config.GMAIL_SCOPES
    )
    creds = flow.run_local_server(port=config.OAUTH_REDIRECT_PORT, prompt="consent")
    _save_creds(creds)
    return creds


def _service():
    creds = authorize()
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def list_thread_ids(max_results: int = 500, query: str | None = None) -> list[str]:
    svc = _service()
    ids: list[str] = []
    page_token: str | None = None
    remaining = max_results
    while remaining > 0:
        batch = min(remaining, 100)
        req = svc.users().threads().list(
            userId="me", maxResults=batch, pageToken=page_token, q=query or ""
        )
        resp = req.execute()
        for t in resp.get("threads", []) or []:
            ids.append(t["id"])
        page_token = resp.get("nextPageToken")
        remaining -= batch
        if not page_token:
            break
    return ids


def get_thread(thread_id: str) -> dict[str, Any]:
    svc = _service()
    raw = svc.users().threads().get(userId="me", id=thread_id, format="full").execute()
    return _normalize_thread(raw)


def get_profile_email() -> str:
    svc = _service()
    prof = svc.users().getProfile(userId="me").execute()
    return prof.get("emailAddress", "")


def get_history_id() -> str | None:
    svc = _service()
    prof = svc.users().getProfile(userId="me").execute()
    return prof.get("historyId")


def list_history_thread_ids(start_history_id: str) -> list[str]:
    svc = _service()
    ids: set[str] = set()
    page_token: str | None = None
    while True:
        resp = svc.users().history().list(
            userId="me",
            startHistoryId=start_history_id,
            historyTypes=["messageAdded"],
            pageToken=page_token,
        ).execute()
        for h in resp.get("history", []) or []:
            for m in h.get("messages", []) or []:
                if m.get("threadId"):
                    ids.add(m["threadId"])
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
    return sorted(ids)


def create_draft(thread_id: str, to: str, subject: str, body: str, in_reply_to: str | None = None) -> dict[str, Any]:
    svc = _service()
    msg = _build_mime(to=to, subject=subject, body=body, in_reply_to=in_reply_to)
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    return svc.users().drafts().create(
        userId="me", body={"message": {"raw": raw, "threadId": thread_id}}
    ).execute()


def send_reply(thread_id: str, to: str, subject: str, body: str, in_reply_to: str | None = None) -> dict[str, Any]:
    svc = _service()
    msg = _build_mime(to=to, subject=subject, body=body, in_reply_to=in_reply_to)
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    return svc.users().messages().send(
        userId="me", body={"raw": raw, "threadId": thread_id}
    ).execute()


def _build_mime(*, to: str, subject: str, body: str, in_reply_to: str | None) -> MIMEText:
    msg = MIMEText(body, "plain", "utf-8")
    msg["To"] = to
    msg["Subject"] = subject
    if in_reply_to:
        msg["In-Reply-To"] = in_reply_to
        msg["References"] = in_reply_to
    return msg


def _normalize_thread(raw: dict[str, Any]) -> dict[str, Any]:
    messages = [_normalize_message(m) for m in raw.get("messages", []) or []]
    subject = ""
    for m in messages:
        if m.get("subject"):
            subject = m["subject"]
            break
    participants = sorted({p for m in messages for p in m.get("participants", [])})
    return {
        "id": raw.get("id"),
        "historyId": raw.get("historyId"),
        "snippet": raw.get("snippet", ""),
        "subject": subject,
        "participants": participants,
        "messages": messages,
    }


def _normalize_message(raw: dict[str, Any]) -> dict[str, Any]:
    payload = raw.get("payload", {}) or {}
    headers = {h["name"].lower(): h["value"] for h in payload.get("headers", []) or []}
    body = _extract_body(payload)
    from_addr = _parse_addrs(headers.get("from", ""))
    to_addrs = _parse_addrs(headers.get("to", ""))
    cc_addrs = _parse_addrs(headers.get("cc", ""))
    participants = sorted({a["email"] for a in from_addr + to_addrs + cc_addrs if a.get("email")})
    return {
        "id": raw.get("id"),
        "threadId": raw.get("threadId"),
        "internalDate": raw.get("internalDate"),
        "labelIds": raw.get("labelIds", []),
        "snippet": raw.get("snippet", ""),
        "subject": headers.get("subject", ""),
        "from": from_addr[0] if from_addr else None,
        "to": to_addrs,
        "cc": cc_addrs,
        "date": headers.get("date", ""),
        "messageId": headers.get("message-id", ""),
        "body": body,
        "participants": participants,
    }


def _parse_addrs(value: str) -> list[dict[str, str]]:
    if not value:
        return []
    out: list[dict[str, str]] = []
    for name, addr in eut.getaddresses([value]):
        if addr:
            out.append({"name": (name or "").strip(), "email": addr.strip().lower()})
    return out


def _extract_body(payload: dict[str, Any]) -> str:
    if not payload:
        return ""
    mime = payload.get("mimeType", "")
    if mime.startswith("text/plain"):
        return _decode(payload.get("body", {}).get("data", ""))
    if mime.startswith("text/html"):
        return _strip_html(_decode(payload.get("body", {}).get("data", "")))
    parts = payload.get("parts", []) or []
    plain = ""
    html = ""
    for p in parts:
        pm = p.get("mimeType", "")
        if pm.startswith("multipart/"):
            nested = _extract_body(p)
            if nested and not plain:
                plain = nested
        elif pm == "text/plain" and not plain:
            plain = _decode(p.get("body", {}).get("data", ""))
        elif pm == "text/html" and not html:
            html = _decode(p.get("body", {}).get("data", ""))
    return plain or _strip_html(html)


def _decode(data: str) -> str:
    if not data:
        return ""
    try:
        return base64.urlsafe_b64decode(data.encode("utf-8")).decode("utf-8", errors="replace")
    except Exception:
        return ""


def _strip_html(html: str) -> str:
    if not html:
        return ""
    import re

    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", html, flags=re.S | re.I)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"</p>", "\n\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
