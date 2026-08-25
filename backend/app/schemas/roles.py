from typing import Optional
from pydantic import BaseModel


class TargetRole(BaseModel):
    id: str
    name: str
    category: Optional[str] = None
    is_custom: bool = False


class RolesListResponse(BaseModel):
    roles: list[TargetRole]


class CustomRoleRequest(BaseModel):
    name: str
