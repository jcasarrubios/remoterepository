from __future__ import annotations

from pathlib import Path
from typing import Iterable

from . import config


_configured = False


def _configure() -> None:
    global _configured
    if _configured:
        return
    if not config.GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Add it to your .env file before using the LLM."
        )
    import google.generativeai as genai

    genai.configure(api_key=config.GEMINI_API_KEY)
    _configured = True


def generate_text(prompt: str, *, system: str | None = None, model: str | None = None) -> str:
    _configure()
    import google.generativeai as genai

    model_name = model or config.GEMINI_MODEL
    gm = genai.GenerativeModel(model_name, system_instruction=system) if system else genai.GenerativeModel(model_name)
    resp = gm.generate_content(prompt)
    return (getattr(resp, "text", None) or "").strip()


def describe_image(image_path: Path, prompt: str = "Extract all visible text from this image verbatim.") -> str:
    _configure()
    import google.generativeai as genai

    gm = genai.GenerativeModel(config.GEMINI_VISION_MODEL)
    with open(image_path, "rb") as fh:
        data = fh.read()
    mime = _guess_image_mime(image_path)
    resp = gm.generate_content([{"mime_type": mime, "data": data}, prompt])
    return (getattr(resp, "text", None) or "").strip()


def _guess_image_mime(path: Path) -> str:
    ext = path.suffix.lower().lstrip(".")
    return {
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "png": "image/png",
        "webp": "image/webp",
        "gif": "image/gif",
    }.get(ext, "image/png")
