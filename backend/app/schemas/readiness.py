from pydantic import BaseModel


class JobReadinessResponse(BaseModel):
    score: float
    strong_skills: list[str]
    needs_improvement_skills: list[str]
    missing_skills: list[str]
    note: str
