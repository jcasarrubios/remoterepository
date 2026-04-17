from __future__ import annotations

import json
import re
from typing import Any

from . import config, email_store, gemini_client


def load_projects() -> dict[str, Any]:
    if not config.PROJECTS_PATH.exists():
        return {"projects": [], "threadToProject": {}}
    try:
        return json.loads(config.PROJECTS_PATH.read_text())
    except Exception:
        return {"projects": [], "threadToProject": {}}


def save_projects(data: dict[str, Any]) -> None:
    config.ensure_dirs()
    config.PROJECTS_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False))


def regenerate_projects(max_threads: int = 200) -> dict[str, Any]:
    threads = email_store.load_threads()
    if not threads:
        data = {"projects": [], "threadToProject": {}}
        save_projects(data)
        return data

    # Build compact summaries for the LLM
    items = []
    for t in list(threads.values())[:max_threads]:
        items.append({
            "id": t.get("id"),
            "subject": t.get("subject", ""),
            "snippet": (t.get("snippet") or "")[:240],
            "participants": t.get("participants", [])[:6],
        })

    prompt = _build_prompt(items)
    try:
        text = gemini_client.generate_text(prompt, system=_SYSTEM)
        parsed = _parse_json(text)
    except Exception as exc:
        parsed = {"projects": [{"name": "Unclustered", "summary": f"LLM unavailable: {exc}", "threadIds": [i['id'] for i in items]}]}

    projects = parsed.get("projects", []) if isinstance(parsed, dict) else []
    thread_to_project: dict[str, str] = {}
    for p in projects:
        name = p.get("name") or "Untitled"
        for tid in p.get("threadIds", []) or []:
            thread_to_project[tid] = name

    # Any threads not assigned go to "Other"
    unassigned = [t.get("id") for t in threads.values() if t.get("id") not in thread_to_project]
    if unassigned:
        projects.append({"name": "Other", "summary": "Threads that didn't fit another cluster.", "threadIds": unassigned})
        for tid in unassigned:
            thread_to_project[tid] = "Other"

    data = {"projects": projects, "threadToProject": thread_to_project}
    save_projects(data)
    return data


_SYSTEM = (
    "You group email threads into coherent work projects. "
    "Return compact JSON only, no prose outside the JSON."
)


def _build_prompt(items: list[dict[str, Any]]) -> str:
    lines = [
        "Cluster these email threads into 3-10 projects. Each project needs a short name,",
        "a one-sentence summary, and the list of thread IDs it contains.",
        "",
        "Respond with JSON of the form:",
        '{"projects":[{"name":"...","summary":"...","threadIds":["..."]}]}',
        "",
        "Threads:",
    ]
    for it in items:
        lines.append(json.dumps(it, ensure_ascii=False))
    return "\n".join(lines)


def _parse_json(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
    try:
        return json.loads(text)
    except Exception:
        match = re.search(r"\{.*\}", text, re.S)
        if match:
            return json.loads(match.group(0))
        raise
