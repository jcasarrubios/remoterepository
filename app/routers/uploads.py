from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from .. import config, uploads as uploads_mod

router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.get("")
def list_uploads():
    return uploads_mod.load_index()


@router.post("")
async def upload(file: UploadFile = File(...), tag: str | None = Form(None)):
    data = await file.read()
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large.")
    if not data:
        raise HTTPException(status_code=400, detail="Empty file.")
    return uploads_mod.ingest(file.filename or "upload", data, tag=tag)


@router.delete("/{upload_id}")
def delete_upload(upload_id: str):
    ok = uploads_mod.delete(upload_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Not found")
    return {"deleted": upload_id}
