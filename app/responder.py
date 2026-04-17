from __future__ import annotations

from typing import Any

from . import email_store, gemini_client, profiles, projects, uploads


def draft_reply(
    thread_id: str,
    *,
    upload_ids: list[str] | None = None,
    tone: str = "professional",
    instructions: str | None = None,
) -> dict[str, Any]:
    thread = email_store.get_thread(thread_id)
    if not thread:
        raise ValueError(f"Thread {thread_id} not found. Sync first.")

    participants = thread.get("participants", [])
    profile_blurbs = []
    for email in participants:
        p = profiles.profile_for(email)
        if not p:
            continue
        name = p["names"][0] if p.get("names") else email
        profile_blurbs.append(
            f"- {name} <{p['email']}> — {p['messageCount']} msgs across {len(p.get('threadIds', []))} threads"
        )

    proj_data = projects.load_projects()
    project_name = proj_data.get("threadToProject", {}).get(thread_id)
    project_summary = ""
    if project_name:
        for p in proj_data.get("projects", []):
            if p.get("name") == project_name:
                project_summary = f"Project: {project_name} — {p.get('summary','')}"
                break

    context_chunks = []
    for uid in upload_ids or []:
        text = uploads.read_text(uid)
        if text.strip():
            context_chunks.append(f"[Context file {uid}]\n{text[:6000]}")

    thread_text = _render_thread(thread)

    system = (
        "You draft replies to emails. Match the requested tone, respond to the most "
        "recent message, stay grounded in the conversation and provided context, and "
        "keep the reply concise. Do not invent facts."
    )
    prompt_parts = [
        f"Tone: {tone}",
    ]
    if instructions:
        prompt_parts.append(f"Additional instructions: {instructions}")
    if project_summary:
        prompt_parts.append(project_summary)
    if profile_blurbs:
        prompt_parts.append("Participants:\n" + "\n".join(profile_blurbs))
    if context_chunks:
        prompt_parts.append("Extra context:\n\n" + "\n\n".join(context_chunks))
    prompt_parts.append("Email thread (oldest first):\n" + thread_text)
    prompt_parts.append("Write only the reply body — no subject line, no quoted history.")

    body = gemini_client.generate_text("\n\n".join(prompt_parts), system=system)

    last = thread["messages"][-1] if thread.get("messages") else {}
    to_email = ""
    if last.get("from"):
        to_email = last["from"].get("email", "")
    subject = thread.get("subject") or last.get("subject") or ""
    if subject and not subject.lower().startswith("re:"):
        subject = f"Re: {subject}"
    return {
        "body": body,
        "to": to_email,
        "subject": subject,
        "inReplyTo": last.get("messageId", ""),
    }


def _render_thread(thread: dict[str, Any]) -> str:
    out = []
    for m in thread.get("messages", []) or []:
        sender = ""
        if m.get("from"):
            sender = f"{m['from'].get('name','')} <{m['from'].get('email','')}>".strip()
        header = f"From: {sender}\nDate: {m.get('date','')}\nSubject: {m.get('subject','')}"
        body = (m.get("body") or m.get("snippet") or "").strip()
        if len(body) > 4000:
            body = body[:4000] + "\n...[truncated]"
        out.append(header + "\n\n" + body)
    return "\n\n---\n\n".join(out)
