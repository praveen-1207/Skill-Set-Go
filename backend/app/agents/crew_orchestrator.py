"""
Runs the full Industry -> Gap -> Curriculum -> Roadmap pipeline in
sequence, threading each agent's output into the next where relevant.
Each agent is still independently callable (see api/gap_analysis.py) for
testing/debugging one stage at a time.
"""

from app.db.supabase_client import get_user_scoped_client
from app.agents.industry_agent import run_industry_agent
from app.agents.skill_gap_agent import run_skill_gap_agent
from app.agents.curriculum_agent import run_curriculum_agent
from app.agents.roadmap_agent import run_roadmap_agent
from app.services.resume_persistence import get_verified_skill_confidence


def run_full_crew(access_token: str, user_id: str, target_role: str, curriculum_id: str | None) -> dict:
    client = get_user_scoped_client(access_token)

    # 1. Industry Skill Analyst
    industry_output = run_industry_agent(target_role)
    industry_skills = [{"name": s.name, "importance": s.importance} for s in industry_output.skills]

    # Gather curriculum skill coverage (empty dict if no curriculum on file yet)
    curriculum_skill_names: list[str] = []
    coverage_map: dict[str, str] = {}
    if curriculum_id:
        subjects = client.table("curriculum_subjects").select("id").eq("curriculum_id", curriculum_id).execute().data
        subject_ids = [s["id"] for s in subjects]
        if subject_ids:
            rows = client.table("curriculum_skills").select("skill_name, coverage_level").in_("curriculum_subject_id", subject_ids).execute().data
            curriculum_skill_names = [r["skill_name"] for r in rows]
            coverage_map = {r["skill_name"].lower(): r["coverage_level"] for r in rows}

    # 2. Student Skill-Gap Analyzer — prefers resume-evidence-verified skills
    # (Phase 5) over the curriculum-coverage proxy (Phase 4) where available.
    verified_confidence = get_verified_skill_confidence(user_id)
    gap_output = run_skill_gap_agent(target_role, industry_skills, coverage_map, verified_confidence)

    # 3. Curriculum Alignment Analyzer
    curriculum_output = run_curriculum_agent(curriculum_skill_names, industry_skills)

    # 4. Roadmap Agent — enrich descriptions for the highest-priority missing skills only,
    # to keep LLM calls bounded regardless of roadmap length.
    top_missing_skills = [item.name for item in gap_output.items if item.status == "missing"][:10]
    roadmap_output = run_roadmap_agent(target_role, top_missing_skills, total_tasks=len(top_missing_skills))

    return {
        "industry": industry_output.model_dump(),
        "skill_gap": gap_output.model_dump(),
        "curriculum": curriculum_output.model_dump(),
        "roadmap_enrichment": roadmap_output.model_dump(),
    }
