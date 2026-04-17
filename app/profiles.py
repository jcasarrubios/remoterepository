from __future__ import annotations

import json
from typing import Any

from . import config, email_store


def build_profiles() -> list[dict[str, Any]]:
    threads = email_store.load_threads()
    profiles: dict[str, dict[str, Any]] = {}
    for thread in threads.values():
        tid = thread.get("id")
        for m in thread.get("messages", []) or []:
            for addr in _iter_addrs(m):
                key = addr["email"].lower()
                if not key:
                    continue
                prof = profiles.setdefault(key, {
                    "email": key,
                    "names": [],
                    "domains": [],
                    "messageCount": 0,
                    "firstSeen": None,
                    "lastSeen": None,
                    "threadIds": [],
                })
                name = (addr.get("name") or "").strip()
                if name and name not in prof["names"]:
                    prof["names"].append(name)
                domain = key.split("@", 1)[1] if "@" in key else ""
                if domain and domain not in prof["domains"]:
                    prof["domains"].append(domain)
                prof["messageCount"] += 1
                ts = m.get("internalDate") or ""
                if ts:
                    if not prof["firstSeen"] or ts < prof["firstSeen"]:
                        prof["firstSeen"] = ts
                    if not prof["lastSeen"] or ts > prof["lastSeen"]:
                        prof["lastSeen"] = ts
                if tid and tid not in prof["threadIds"]:
                    prof["threadIds"].append(tid)
    result = sorted(profiles.values(), key=lambda p: p["messageCount"], reverse=True)
    config.ensure_dirs()
    config.PROFILES_PATH.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    return result


def load_profiles() -> list[dict[str, Any]]:
    if not config.PROFILES_PATH.exists():
        return []
    try:
        return json.loads(config.PROFILES_PATH.read_text())
    except Exception:
        return []


def profile_for(email: str) -> dict[str, Any] | None:
    email = (email or "").lower()
    for p in load_profiles():
        if p.get("email") == email:
            return p
    return None


def _iter_addrs(message: dict[str, Any]):
    if message.get("from"):
        yield message["from"]
    for a in message.get("to", []) or []:
        yield a
    for a in message.get("cc", []) or []:
        yield a
