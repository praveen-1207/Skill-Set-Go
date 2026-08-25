from typing import Optional
from pydantic import BaseModel


class ResumeSkill(BaseModel):
    name: str
    claimed_level: Optional[str] = None


class ResumeProject(BaseModel):
    name: str
    technologies: list[str] = []
    description: Optional[str] = None


class ResumeCertification(BaseModel):
    name: str
    provider: Optional[str] = None
    related_skills: list[str] = []


class ResumeExperience(BaseModel):
    role: str
    organization: Optional[str] = None
    technologies: list[str] = []
    duration: Optional[str] = None


class ResumeUploadResponse(BaseModel):
    resume_id: str
    status: str
    skills: list[ResumeSkill]
    projects: list[ResumeProject]
    certifications: list[ResumeCertification]
    experience: list[ResumeExperience]
    education: list[str]
    unsupported_claims: list[str]
