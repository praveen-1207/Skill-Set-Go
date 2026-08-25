from pydantic import BaseModel


class IndustrySkill(BaseModel):
    name: str
    importance: float
    source_count: int | None = None


class IndustryProfileResponse(BaseModel):
    role: str
    skills: list[IndustrySkill]
    note: str | None = None
