from pydantic import BaseModel


class CurriculumSkill(BaseModel):
    skill_name: str
    coverage_level: str = "medium"


class CurriculumSubject(BaseModel):
    subject_name: str
    raw_excerpt: str | None = None
    skills: list[CurriculumSkill] = []


class CurriculumUploadResponse(BaseModel):
    curriculum_id: str
    status: str
    subjects: list[CurriculumSubject]


class CurriculumGapResponse(BaseModel):
    curriculum_id: str
    job_role: str
    alignment_percent: float
    covered_skills: list[str]
    partially_covered_skills: list[str]
    missing_skills: list[str]
