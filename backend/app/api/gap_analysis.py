"""
CrewAI agent endpoints (Phase 4).

- Individual endpoints let you test/debug one agent at a time.
- `/gap-analysis/run-crew` runs the full pipeline in sequence for normal use.

All agents gracefully fall back to their deterministic Phase 2/3 logic if
GEMINI_API_KEY isn't configured — nothing here requires an LLM key to work.
"""

from fastapi import APIRouter, Depends, HTTPException

from app.db.supabase_client import get_user_scoped_client
from app.agents.industry_agent import run_industry_agent
from app.agents.skill_gap_agent import run_skill_gap_agent
from app.agents.curriculum_agent import run_curriculum_agent
from app.agents.roadmap_agent import run_roadmap_agent
from app.agents.crew_orchestrator import run_full_crew
from app.services.job_service import get_or_build_industry_profile
from app.services.resume_persistence import get_verified_skill_confidence
from app.services.job_readiness_service import compute_job_readiness
from app.services.roadmap_persistence import compute_progress
from app.schemas.readiness import JobReadinessResponse
from app.schemas.agent_outputs import (
    IndustryAgentOutput, SkillGapAgentOutput, CurriculumAgentOutput, RoadmapAgentOutput,
)
from app.utils.auth_dependency import get_current_user, AuthedUser

router = APIRouter(prefix="/gap-analysis", tags=["gap-analysis"])


def _get_profile(client, user_id: str) -> dict:
    profile = client.table("profiles").select("*").eq("id", user_id).maybe_single().execute().data
    if not profile or not profile.get("onboarding_complete"):
        raise HTTPException(status_code=422, detail={"error": {"code": "PROFILE_INCOMPLETE", "message": "Complete onboarding first."}})
    return profile


def _get_curriculum_coverage(client, curriculum_id: str | None) -> tuple[list[str], dict[str, str]]:
    if not curriculum_id:
        return [], {}
    subjects = client.table("curriculum_subjects").select("id").eq("curriculum_id", curriculum_id).execute().data
    subject_ids = [s["id"] for s in subjects]
    if not subject_ids:
        return [], {}
    rows = client.table("curriculum_skills").select("skill_name, coverage_level").in_("curriculum_subject_id", subject_ids).execute().data
    names = [r["skill_name"] for r in rows]
    coverage = {r["skill_name"].lower(): r["coverage_level"] for r in rows}
    return names, coverage


# ---------- Individual agent endpoints (testing/debugging) ----------

@router.get("/agents/industry", response_model=IndustryAgentOutput)
def industry_agent_endpoint(role: str, user: AuthedUser = Depends(get_current_user)):
    return run_industry_agent(role)


@router.get("/agents/skill-gap", response_model=SkillGapAgentOutput)
def skill_gap_agent_endpoint(curriculum_id: str | None = None, user: AuthedUser = Depends(get_current_user)):
    client = get_user_scoped_client(user.access_token)
    profile = _get_profile(client, user.user_id)
    industry = get_or_build_industry_profile(profile["target_role"])
    _, coverage = _get_curriculum_coverage(client, curriculum_id)
    verified = get_verified_skill_confidence(user.user_id)
    return run_skill_gap_agent(profile["target_role"], industry["skills"], coverage, verified)


@router.get("/agents/curriculum", response_model=CurriculumAgentOutput)
def curriculum_agent_endpoint(curriculum_id: str, user: AuthedUser = Depends(get_current_user)):
    client = get_user_scoped_client(user.access_token)
    profile = _get_profile(client, user.user_id)
    industry = get_or_build_industry_profile(profile["target_role"])
    skill_names, _ = _get_curriculum_coverage(client, curriculum_id)
    return run_curriculum_agent(skill_names, industry["skills"])


@router.get("/agents/roadmap", response_model=RoadmapAgentOutput)
def roadmap_agent_endpoint(skills: str, user: AuthedUser = Depends(get_current_user)):
    """`skills` is a comma-separated list, e.g. ?skills=Python,Docker,AWS"""
    client = get_user_scoped_client(user.access_token)
    profile = _get_profile(client, user.user_id)
    skill_list = [s.strip() for s in skills.split(",") if s.strip()]
    return run_roadmap_agent(profile["target_role"], skill_list, total_tasks=len(skill_list))


# ---------- Combined pipeline (normal use) ----------

@router.post("/run-crew")
def run_crew_endpoint(curriculum_id: str | None = None, user: AuthedUser = Depends(get_current_user)):
    client = get_user_scoped_client(user.access_token)
    profile = _get_profile(client, user.user_id)
    return run_full_crew(user.access_token, user.user_id, profile["target_role"], curriculum_id)


@router.get("/readiness", response_model=JobReadinessResponse)
def readiness_endpoint(roadmap_id: str | None = None, user: AuthedUser = Depends(get_current_user)):
    """
    Job Readiness Score (Phase 6). Not a guarantee of employment outcomes —
    see the `note` field, always populated in the response (Rule 15).
    """
    client = get_user_scoped_client(user.access_token)
    profile = _get_profile(client, user.user_id)

    industry = get_or_build_industry_profile(profile["target_role"])
    verified = get_verified_skill_confidence(user.user_id)
    gap_output = run_skill_gap_agent(profile["target_role"], industry["skills"], {}, verified)

    roadmap_completion = 0.0
    if roadmap_id:
        roadmap = client.table("roadmaps").select("start_date").eq("id", roadmap_id).eq("student_id", user.user_id).maybe_single().execute()
        if roadmap.data:
            stats = compute_progress(user.user_id, roadmap_id, roadmap.data["start_date"])
            roadmap_completion = stats["completion_percent"]

    projects = client.table("projects").select("id", count="exact").eq("student_id", user.user_id).execute()
    certs = client.table("certifications").select("id", count="exact").eq("student_id", user.user_id).execute()

    return compute_job_readiness(
        [item.model_dump() for item in gap_output.items],
        roadmap_completion,
        projects.count or 0,
        certs.count or 0,
    )
