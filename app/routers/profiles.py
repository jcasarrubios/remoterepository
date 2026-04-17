from fastapi import APIRouter

from .. import profiles as profiles_mod

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.get("")
def list_profiles():
    return profiles_mod.load_profiles()


@router.post("/rebuild")
def rebuild():
    return profiles_mod.build_profiles()


@router.get("/{email}")
def get_profile(email: str):
    return profiles_mod.profile_for(email) or {}
