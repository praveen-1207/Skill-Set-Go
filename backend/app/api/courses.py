"""
Course/resource recommendation endpoints (Phase 7).
"""

from fastapi import APIRouter, Depends

from app.services.course_service import get_course_recommendations
from app.utils.auth_dependency import get_current_user, AuthedUser

router = APIRouter(prefix="/courses", tags=["courses"])


@router.get("/recommendations")
def recommendations(skills: str, user: AuthedUser = Depends(get_current_user)):
    """`skills` is a comma-separated list, e.g. ?skills=Python,Docker,AWS"""
    skill_list = [s.strip() for s in skills.split(",") if s.strip()]
    return get_course_recommendations(skill_list)
