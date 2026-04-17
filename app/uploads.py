from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from . import config, gemini_client


TEXT_EXTS = {".txt", ".md", ".markdown", ".csv", ".log"}
PDF_EXTS = {".pdf"}
DOCX_EXTS = {".docx"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


def load_index() -> list[dict[str, Any]]:
    if not config.UPLOADS_INDEX_PATH.exists():
        return []
    try:
        return json.loads(config.UPLOADS_INDEX_PATH.read_text())
    except Exception:
        return []


def save_index(items: list[dict[str, Any]]) -> None:
    config.ensure_dirs()
    config.UPLOADS_INDEX_PATH.write_text(json.dumps(items, indent=2, ensure_ascii=False))


def ingest(filename: str, data: bytes, *, tag: str | None = None) -> dict[str, Any]:
    config.ensure_dirs()
    uid = uuid.uuid4().hex[:12]
    safe = Path(filename).name
    ext = Path(safe).suffix.lower()
    stored = config.UPLOADS_DIR / f"{uid}{ext}"
    stored.write_bytes(data)

    text = _extract_text(stored, ext)
    text_path = config.UPLOADS_DIR / f"{uid}.txt"
    text_path.write_text(text or "", encoding="utf-8")

    record = {
        "id": uid,
        "filename": safe,
        "ext": ext,
        "size": len(data),
        "tag": tag or "",
        "path": str(stored.relative_to(config.BASE_DIR)),
        "textPath": str(text_path.relative_to(config.BASE_DIR)),
        "preview": (text or "")[:400],
        "hasText": bool(text and text.strip()),
    }
    items = load_index()
    items.append(record)
    save_index(items)
    return record


def delete(upload_id: str) -> bool:
    items = load_index()
    remaining = []
    removed = False
    for it in items:
        if it["id"] == upload_id:
            removed = True
            for key in ("path", "textPath"):
                p = config.BASE_DIR / it.get(key, "")
                if p.exists():
                    try:
                        p.unlink()
                    except OSError:
                        pass
            continue
        remaining.append(it)
    if removed:
        save_index(remaining)
    return removed


def read_text(upload_id: str) -> str:
    for it in load_index():
        if it["id"] == upload_id:
            p = config.BASE_DIR / it.get("textPath", "")
            if p.exists():
                return p.read_text(encoding="utf-8", errors="replace")
    return ""


def _extract_text(path: Path, ext: str) -> str:
    try:
        if ext in TEXT_EXTS:
            return path.read_text(encoding="utf-8", errors="replace")
        if ext in PDF_EXTS:
            return _pdf_text(path)
        if ext in DOCX_EXTS:
            return _docx_text(path)
        if ext in IMAGE_EXTS:
            return _image_text(path)
    except Exception as exc:
        return f"[extraction failed: {exc}]"
    return ""


def _pdf_text(path: Path) -> str:
    import pdfplumber

    out = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            out.append(page.extract_text() or "")
    return "\n\n".join(out).strip()


def _docx_text(path: Path) -> str:
    import docx

    doc = docx.Document(str(path))
    return "\n".join(p.text for p in doc.paragraphs).strip()


def _image_text(path: Path) -> str:
    try:
        return gemini_client.describe_image(path)
    except Exception as exc:
        return f"[image extraction failed: {exc}]"
