"""
Roadmap Update Engine (Phase 6).

Rule 16: "The system should not regenerate everything unnecessarily.
Preserve completed tasks. Only modify future tasks when required."

Given fresh skill-gap results (post resume upload or milestone), this:
1. Finds skills the student now has strong evidence for (matched status)
   that still have PENDING future tasks in the active roadmap.
2. Auto-skips the introductory tasks for those skills (marks `skipped`,
   not `completed` — the student didn't do the work, the roadmap is just
   no longer the best use of their time there) and leaves any already-
   `completed` tasks untouched.
3. Leaves everything else (in-progress, other skills, past days) alone.

Lighter-weight alternative to a full `roadmap_service.generate_roadmap_structure`
regenerate for the common case (resume upload after a roadmap already
exists). Full regeneration is still available via `POST /roadmap/generate`.
"""

from app.db.supabase_client import get_service_client


def update_roadmap_from_gap_results(roadmap_id: str, skill_gap_items: list[dict]) -> dict:
    client = get_service_client()
    now_strong_skills = {item["name"] for item in skill_gap_items if item["status"] == "matched"}

    if not now_strong_skills:
        return {"skipped_task_count": 0, "affected_skills": []}

    all_tasks = (
        client.table("roadmap_tasks")
        .select("*, roadmap_months!inner(roadmap_year_id, roadmap_years!inner(roadmap_id))")
        .eq("status", "pending")
        .execute()
        .data
    )
    roadmap_pending_tasks = [
        t for t in all_tasks
        if t["roadmap_months"]["roadmap_years"]["roadmap_id"] == roadmap_id
        and t["skill_name"] in now_strong_skills
    ]

    affected_skills = set()
    for task in roadmap_pending_tasks:
        client.table("roadmap_tasks").update({"status": "skipped"}).eq("id", task["id"]).execute()
        affected_skills.add(task["skill_name"])

    return {"skipped_task_count": len(roadmap_pending_tasks), "affected_skills": sorted(affected_skills)}
