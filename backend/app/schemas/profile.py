from typing import Literal, Optional
from pydantic import BaseModel

AcademicYear = Literal["1st", "2nd", "3rd", "4th"]


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    college_name: Optional[str] = None
    department: Optional[str] = None
    current_year: Optional[AcademicYear] = None
    graduation_year: Optional[int] = None
    target_role: Optional[str] = None


class ProfileResponse(BaseModel):
    id: str
    full_name: Optional[str] = None
    college_name: Optional[str] = None
    department: Optional[str] = None
    current_year: Optional[AcademicYear] = None
    graduation_year: Optional[int] = None
    target_role: Optional[str] = None
    roadmap_horizon_yrs: Optional[int] = None
    onboarding_complete: bool = False
