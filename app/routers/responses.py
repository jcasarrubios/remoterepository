from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .. import gmail_client, responder

router = APIRouter(prefix="/responses", tags=["responses"])


class DraftRequest(BaseModel):
    thread_id: str
    upload_ids: list[str] | None = None
    tone: str = "professional"
    instructions: str | None = None


class SendRequest(BaseModel):
    thread_id: str
    body: str
    to: str
    subject: str
    in_reply_to: str | None = None
    as_draft: bool = True


@router.post("/draft")
def draft(req: DraftRequest):
    try:
        return responder.draft_reply(
            req.thread_id,
            upload_ids=req.upload_ids,
            tone=req.tone,
            instructions=req.instructions,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/send")
def send(req: SendRequest):
    try:
        if req.as_draft:
            return gmail_client.create_draft(req.thread_id, req.to, req.subject, req.body, req.in_reply_to)
        return gmail_client.send_reply(req.thread_id, req.to, req.subject, req.body, req.in_reply_to)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
