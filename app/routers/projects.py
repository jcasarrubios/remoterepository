from fastapi import APIRouter, HTTPException

from .. import projects as projects_mod

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("")
def list_projects():
    return projects_mod.load_projects()


@router.post("/regenerate")
def regenerate():
    try:
        return projects_mod.regenerate_projects()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
