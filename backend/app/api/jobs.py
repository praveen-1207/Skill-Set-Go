"""
Industry skill analysis endpoints (Phase 2).
"""

from fastapi import APIRouter, Depends

from app.schemas.jobs import IndustryProfileResponse
from app.services.job_service import get_or_build_industry_profile
from app.utils.auth_dependency import get_current_user, AuthedUser

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/industry-profile", response_model=IndustryProfileResponse)
def industry_profile(role: str, refresh: bool = False, user: AuthedUser = Depends(get_current_user)):
    """
    Returns the (cached, role-level) industry skill profile for the given
    target role. `refresh=true` forces a re-fetch from the job source
    adapter instead of using the cached profile.
    """
    return get_or_build_industry_profile(role, force_refresh=refresh)
