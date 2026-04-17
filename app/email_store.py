from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import config


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text())
    except Exception:
        return default


def _write_json(path: Path, data: Any) -> None:
    config.ensure_dirs()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False))


def load_threads() -> dict[str, dict[str, Any]]:
    data = _read_json(config.THREADS_PATH, {})
    if isinstance(data, list):
        return {t.get("id"): t for t in data if t.get("id")}
    return data or {}


def save_threads(threads: dict[str, dict[str, Any]]) -> None:
    _write_json(config.THREADS_PATH, threads)


def upsert_threads(new_threads: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    store = load_threads()
    for t in new_threads:
        tid = t.get("id")
        if not tid:
            continue
        store[tid] = t
    save_threads(store)
    return store


def list_summaries(
    project_filter: str | None = None,
    profile_filter: str | None = None,
    project_map: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    threads = load_threads()
    out = []
    for t in threads.values():
        if profile_filter and profile_filter.lower() not in {p.lower() for p in t.get("participants", [])}:
            continue
        if project_filter and project_map is not None:
            if project_map.get(t.get("id", "")) != project_filter:
                continue
        last = _last_date(t)
        out.append({
            "id": t.get("id"),
            "subject": t.get("subject") or "(no subject)",
            "snippet": t.get("snippet", ""),
            "participants": t.get("participants", []),
            "messageCount": len(t.get("messages", [])),
            "lastDate": last,
        })
    out.sort(key=lambda x: x.get("lastDate") or "", reverse=True)
    return out


def get_thread(thread_id: str) -> dict[str, Any] | None:
    return load_threads().get(thread_id)


def load_sync_state() -> dict[str, Any]:
    return _read_json(config.SYNC_STATE_PATH, {})


def save_sync_state(state: dict[str, Any]) -> None:
    _write_json(config.SYNC_STATE_PATH, state)


def _last_date(thread: dict[str, Any]) -> str:
    msgs = thread.get("messages", [])
    if not msgs:
        return ""
    return max((m.get("internalDate", "") or "") for m in msgs)
