"""
Every agent output is validated against one of these before being
persisted or returned (Rule 28: never use uncontrolled LLM output
directly for DB/API operations).
"""

from typing import Optional
from pydantic import BaseModel


class IndustryAgentSkill(BaseModel):
    name: str
    importance: float
    must_have: bool = True


class IndustryAgentOutput(BaseModel):
    role: str
    skills: list[IndustryAgentSkill]
    source: str  # "llm_refined" | "deterministic"


class SkillGapItem(BaseModel):
    name: str
    status: str  # "matched" | "partial" | "missing"
    industry_importance: float
    gap_score: float
    priority: str  # "low" | "medium" | "high" | "critical"


class SkillGapAgentOutput(BaseModel):
    target_role: str
    matched_skills: list[str]
    partial_skills: list[str]
    missing_skills: list[str]
    items: list[SkillGapItem]
    note: Optional[str] = None
    source: str


class CurriculumAgentOutput(BaseModel):
    alignment_percent: float
    covered_skills: list[str]
    partially_covered_skills: list[str]
    missing_skills: list[str]
    commentary: Optional[str] = None
    source: str


class ResumeAgentSkillAssessment(BaseModel):
    name: str
    claimed_level: Optional[str] = None
    evidence_count: int
    derived_proficiency: str
    confidence: float
    flag: Optional[str] = None  # e.g. "claimed Advanced but evidence is weak"


class ResumeAgentOutput(BaseModel):
    resume_id: str
    skills: list[ResumeAgentSkillAssessment]
    projects_found: int
    certifications_found: int
    experience_found: int
    unsupported_claims: list[str]
    source: str


class RoadmapAgentTaskEnrichment(BaseModel):
    skill_name: str
    enriched_description: str


class RoadmapAgentOutput(BaseModel):
    target_role: str
    total_tasks: int
    enrichments: list[RoadmapAgentTaskEnrichment]
    source: str
