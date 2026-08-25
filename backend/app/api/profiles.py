from fastapi import APIRouter, Depends, HTTPException

from app.db.supabase_client import get_user_scoped_client
from app.schemas.profile import ProfileResponse, ProfileUpdateRequest
from app.utils.auth_dependency import get_current_user, AuthedUser
from app.utils.roadmap_horizon import compute_roadmap_horizon_years

router = APIRouter(prefix="/profiles", tags=["profiles"])

REQUIRED_ONBOARDING_FIELDS = ["full_name", "college_name", "department", "current_year", "graduation_year", "target_role"]


@router.get("/me", response_model=ProfileResponse)
def get_my_profile(user: AuthedUser = Depends(get_current_user)):
    client = get_user_scoped_client(user.access_token)
    result = client.table("profiles").select("*").eq("id", user.user_id).maybe_single().execute()
    if not result.data:
        # Profile row is created at signup trigger time; if missing, return a blank shell.
        return ProfileResponse(id=user.user_id, onboarding_complete=False)
    return ProfileResponse(**result.data)


@router.put("/me", response_model=ProfileResponse)
def update_my_profile(payload: ProfileUpdateRequest, user: AuthedUser = Depends(get_current_user)):
    client = get_user_scoped_client(user.access_token)

    updates = payload.model_dump(exclude_none=True)

    if "current_year" in updates:
        try:
            updates["roadmap_horizon_yrs"] = compute_roadmap_horizon_years(updates["current_year"])
        except ValueError as e:
            raise HTTPException(status_code=422, detail={"error": {"code": "VALIDATION_ERROR", "message": str(e)}})

    # Determine onboarding completion server-side (client cannot set this directly).
    existing = client.table("profiles").select("*").eq("id", user.user_id).maybe_single().execute()
    merged = {**(existing.data or {}), **updates}
    updates["onboarding_complete"] = all(merged.get(f) for f in REQUIRED_ONBOARDING_FIELDS)

    result = (
        client.table("profiles")
        .upsert({"id": user.user_id, **updates})
        .execute()
    )
    return ProfileResponse(**result.data[0])
