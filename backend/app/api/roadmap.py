"""
Personalized roadmap generation, retrieval, and task-status endpoints
(Phase 3).
"""

from fastapi import APIRouter, Depends, HTTPException

from app.db.supabase_client import get_user_scoped_client
from app.schemas.roadmap import (
    RoadmapGenerateRequest, RoadmapGenerateResponse, RoadmapTask,
    RoadmapProgressResponse, TaskStatusUpdateRequest, RoadmapUpdateResponse,
)
from app.services.job_service import get_or_build_industry_profile
from app.services.curriculum_comparator import compare_curriculum_to_industry
from app.services.roadmap_service import generate_roadmap_structure
from app.services.roadmap_persistence import (
    persist_roadmap, get_roadmap_first_n_days, update_task_status, compute_progress,
)
from app.services.roadmap_updater import update_roadmap_from_gap_results
from app.services.resume_persistence import get_verified_skill_confidence
from app.agents.skill_gap_agent import run_skill_gap_agent
from app.services.nudge_service import build_nudge
from app.utils.auth_dependency import get_current_user, AuthedUser

router = APIRouter(prefix="/roadmap", tags=["roadmap"])


def _flatten_task_row(row: dict) -> RoadmapTask:
    return RoadmapTask(
        id=row["id"],
        day_number=row["day_number"],
        week_number=row["week_number"],
        skill_name=row["skill_name"],
        topic=row["topic"],
        description=row.get("description"),
        duration_minutes=row["duration_minutes"],
        difficulty=row["difficulty"],
        priority=row["priority"],
        project_task=row.get("project_task"),
        status=row["status"],
        completed_at=row.get("completed_at"),
    )


@router.post("/generate", response_model=RoadmapGenerateResponse, status_code=201)
def generate_roadmap(payload: RoadmapGenerateRequest, user: AuthedUser = Depends(get_current_user)):
    client = get_user_scoped_client(user.access_token)

    profile = client.table("profiles").select("*").eq("id", user.user_id).maybe_single().execute().data
    if not profile or not profile.get("onboarding_complete"):
        raise HTTPException(status_code=422, detail={"error": {"code": "PROFILE_INCOMPLETE", "message": "Complete onboarding before generating a roadmap."}})

    target_role = profile["target_role"]
    horizon_years = profile["roadmap_horizon_yrs"]

    industry = get_or_build_industry_profile(target_role)
    industry_skills = industry["skills"]

    missing_skills: list[str] = []
    if payload.curriculum_id:
        subjects = client.table("curriculum_subjects").select("id").eq("curriculum_id", payload.curriculum_id).execute().data
        subject_ids = [s["id"] for s in subjects]
        curriculum_skill_names = []
        if subject_ids:
            rows = client.table("curriculum_skills").select("skill_name").in_("curriculum_subject_id", subject_ids).execute().data
            curriculum_skill_names = [r["skill_name"] for r in rows]
        comparison = compare_curriculum_to_industry(curriculum_skill_names, industry_skills)
        missing_skills = comparison["missing_skills"]
    else:
        # No curriculum on file yet: every industry skill counts as a gap.
        missing_skills = [s["name"] for s in industry_skills]

    calendar = generate_roadmap_structure(missing_skills, industry_skills, horizon_years)
    roadmap_id = persist_roadmap(user.user_id, target_role, horizon_years, calendar, curriculum_id=payload.curriculum_id)

    first_30 = get_roadmap_first_n_days(roadmap_id, n=30)
    total_tasks = sum(len(m["tasks"]) for y in calendar for m in y["months"])

    return RoadmapGenerateResponse(
        roadmap_id=roadmap_id,
        target_role=target_role,
        horizon_years=horizon_years,
        total_tasks=total_tasks,
        first_30_days=[_flatten_task_row(t) for t in first_30],
    )


@router.get("/{roadmap_id}/first-30-days", response_model=list[RoadmapTask])
def first_30_days(roadmap_id: str, user: AuthedUser = Depends(get_current_user)):
    tasks = get_roadmap_first_n_days(roadmap_id, n=30)
    return [_flatten_task_row(t) for t in tasks]


@router.patch("/tasks/{task_id}", response_model=RoadmapTask)
def update_status(task_id: str, payload: TaskStatusUpdateRequest, user: AuthedUser = Depends(get_current_user)):
    if payload.status not in ("pending", "in_progress", "completed", "skipped"):
        raise HTTPException(status_code=422, detail={"error": {"code": "VALIDATION_ERROR", "message": "Invalid status value."}})
    updated = update_task_status(user.access_token, task_id, payload.status)
    return _flatten_task_row(updated)


@router.get("/{roadmap_id}/progress", response_model=RoadmapProgressResponse)
def progress(roadmap_id: str, user: AuthedUser = Depends(get_current_user)):
    client = get_user_scoped_client(user.access_token)
    roadmap = client.table("roadmaps").select("start_date").eq("id", roadmap_id).eq("student_id", user.user_id).maybe_single().execute()
    if not roadmap.data:
        raise HTTPException(status_code=404, detail={"error": {"code": "NOT_FOUND", "message": "Roadmap not found."}})

    stats = compute_progress(user.user_id, roadmap_id, roadmap.data["start_date"])

    nudge_message = None
    if stats["days_behind"] > 0:
        next_pending = (
            client.table("roadmap_tasks")
            .select("topic, day_number, roadmap_months!inner(roadmap_year_id, roadmap_years!inner(roadmap_id))")
            .eq("status", "pending")
            .order("day_number")
            .execute()
            .data
        )
        next_for_this_roadmap = next(
            (t for t in next_pending if t["roadmap_months"]["roadmap_years"]["roadmap_id"] == roadmap_id), None
        )
        nudge_message = build_nudge(stats["days_behind"], next_for_this_roadmap["topic"] if next_for_this_roadmap else None)

    return RoadmapProgressResponse(roadmap_id=roadmap_id, nudge_message=nudge_message, **stats)


@router.post("/{roadmap_id}/update-from-gap", response_model=RoadmapUpdateResponse)
def update_from_gap(roadmap_id: str, user: AuthedUser = Depends(get_current_user)):
    """
    Adaptive update (Phase 6, Rule 16): re-runs the skill-gap analysis with
    the student's latest resume evidence and auto-skips pending roadmap
    tasks for skills they've now demonstrated strong evidence for.
    Preserves completed tasks and everything else untouched.
    """
    client = get_user_scoped_client(user.access_token)
    roadmap = client.table("roadmaps").select("target_role").eq("id", roadmap_id).eq("student_id", user.user_id).maybe_single().execute()
    if not roadmap.data:
        raise HTTPException(status_code=404, detail={"error": {"code": "NOT_FOUND", "message": "Roadmap not found."}})

    target_role = roadmap.data["target_role"]
    industry = get_or_build_industry_profile(target_role)
    verified = get_verified_skill_confidence(user.user_id)
    gap_output = run_skill_gap_agent(target_role, industry["skills"], {}, verified)

    result = update_roadmap_from_gap_results(roadmap_id, [item.model_dump() for item in gap_output.items])
    return RoadmapUpdateResponse(roadmap_id=roadmap_id, **result)
