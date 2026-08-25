from fastapi import APIRouter, Depends
from uuid import uuid4

from app.db.supabase_client import get_user_scoped_client
from app.schemas.roles import RolesListResponse, TargetRole, CustomRoleRequest
from app.utils.auth_dependency import get_current_user, AuthedUser

router = APIRouter(prefix="/roles", tags=["roles"])

# Seed categories from the product spec (section 4). In Phase 1 these are
# served directly; Phase 2 backs them with the `target_roles` table + admin
# management, but the response contract stays identical.
SEED_ROLES = [
    "AI / Machine Learning", "Generative AI", "Data Science", "Data Analytics",
    "Full Stack Development", "Frontend Development", "Backend Development",
    "Mobile Development", "Cybersecurity", "Cloud / DevOps", "UI/UX",
    "Game Development", "Computer Vision",
]


@router.get("", response_model=RolesListResponse)
def list_roles(q: str | None = None):
    roles = [TargetRole(id=str(uuid4()), name=name, category=name, is_custom=False) for name in SEED_ROLES]
    if q:
        roles = [r for r in roles if q.lower() in r.name.lower()]
    return RolesListResponse(roles=roles)


@router.post("/custom", response_model=TargetRole, status_code=201)
def add_custom_role(payload: CustomRoleRequest, user: AuthedUser = Depends(get_current_user)):
    client = get_user_scoped_client(user.access_token)
    result = client.table("target_roles").insert({
        "name": payload.name,
        "is_custom": True,
    }).execute()
    row = result.data[0]
    return TargetRole(id=row["id"], name=row["name"], is_custom=True)
