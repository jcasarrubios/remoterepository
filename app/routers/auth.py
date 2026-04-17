from fastapi import APIRouter, HTTPException

from .. import gmail_client

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/status")
def status():
    return {"authorized": gmail_client.is_authorized()}


@router.post("/login")
def login():
    try:
        gmail_client.authorize()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    email = ""
    try:
        email = gmail_client.get_profile_email()
    except Exception:
        pass
    return {"authorized": True, "email": email}
