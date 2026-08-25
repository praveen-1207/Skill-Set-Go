"""
Persists a generated roadmap structure (from roadmap_service) into the
roadmaps / roadmap_years / roadmap_months / roadmap_tasks tables, and
reads it back for the API layer.

Writes use the service-role client because roadmap_years/months are
backend-generated (students don't insert them directly); roadmap_tasks
status updates go through the user-scoped client so RLS still applies to
that one mutable field.
"""

from app.db.supabase_client import get_service_client, get_user_scoped_client


def persist_roadmap(student_id: str, target_role: str, horizon_years: int, calendar: list[dict], curriculum_id: str | None = None) -> str:
    client = get_service_client()

    # Mark any existing active roadmap for this role as superseded, so the
    # student always has one clear "current" plan (Rule 16: preserve
    # completed tasks — this simply retires the old plan rather than
    # deleting it).
    client.table("roadmaps").update({"status": "superseded"}).eq("student_id", student_id).eq("target_role", target_role).eq("status", "active").execute()

    roadmap = client.table("roadmaps").insert({
        "student_id": student_id,
        "target_role": target_role,
        "horizon_years": horizon_years,
        "source_curriculum_id": curriculum_id,
    }).execute().data[0]
    roadmap_id = roadmap["id"]

    year_themes = {1: "Foundations", 2: "Core Skills", 3: "Advanced & Specialization", 4: "Portfolio & Placement Prep"}

    for year in calendar:
        year_row = client.table("roadmap_years").insert({
            "roadmap_id": roadmap_id,
            "year_number": year["year_number"],
            "theme": year_themes.get(year["year_number"], "Continued Growth"),
        }).execute().data[0]

        for month in year["months"]:
            month_row = client.table("roadmap_months").insert({
                "roadmap_year_id": year_row["id"],
                "month_number": month["month_number"],
            }).execute().data[0]

            task_rows = [
                {
                    "roadmap_month_id": month_row["id"],
                    "week_number": t["week_number"],
                    "day_number": t["day_number"],
                    "skill_name": t["skill_name"],
                    "topic": t["topic"],
                    "description": t["description"],
                    "duration_minutes": t["duration_minutes"],
                    "difficulty": t["difficulty"],
                    "priority": t["priority"],
                    "project_task": t.get("project_task"),
                }
                for t in month["tasks"]
            ]
            if task_rows:
                client.table("roadmap_tasks").insert(task_rows).execute()

    return roadmap_id


def get_active_roadmap_summary(student_id: str, target_role: str) -> dict | None:
    client = get_service_client()
    roadmap = client.table("roadmaps").select("*").eq("student_id", student_id).eq("target_role", target_role).eq("status", "active").maybe_single().execute()
    return roadmap.data


def get_roadmap_first_n_days(roadmap_id: str, n: int = 30) -> list[dict]:
    client = get_service_client()
    tasks = (
        client.table("roadmap_tasks")
        .select("*, roadmap_months!inner(roadmap_year_id, roadmap_years!inner(roadmap_id))")
        .execute()
    )
    # Supabase python client doesn't support deep filtering by grandparent FK
    # cleanly, so filter in Python for this bounded (<=30-day) query.
    filtered = [
        t for t in tasks.data
        if t["roadmap_months"]["roadmap_years"]["roadmap_id"] == roadmap_id
    ]
    filtered.sort(key=lambda t: t["day_number"])
    return filtered[:n]


def get_today_task(access_token: str, roadmap_id: str, current_day_number: int) -> dict | None:
    client = get_user_scoped_client(access_token)
    tasks = client.table("roadmap_tasks").select("*, roadmap_months!inner(roadmap_year_id, roadmap_years!inner(roadmap_id))").eq("day_number", current_day_number).execute()
    for t in tasks.data:
        if t["roadmap_months"]["roadmap_years"]["roadmap_id"] == roadmap_id:
            return t
    return None


def update_task_status(access_token: str, task_id: str, status: str) -> dict:
    client = get_user_scoped_client(access_token)
    from datetime import datetime, timezone
    updates = {"status": status}
    if status == "completed":
        updates["completed_at"] = datetime.now(timezone.utc).isoformat()
    result = client.table("roadmap_tasks").update(updates).eq("id", task_id).execute()
    return result.data[0]


def compute_progress(student_id: str, roadmap_id: str, start_date_str: str) -> dict:
    """
    Deterministic progress calc: expected day vs. actually-completed count,
    used both for the dashboard and the (Phase 6) nudge system.
    """
    from datetime import date

    client = get_service_client()
    tasks = (
        client.table("roadmap_tasks")
        .select("day_number, status")
        .execute()
    )
    # Same grandparent-filter limitation as above; fine at this data scale.
    all_tasks = client.table("roadmap_tasks").select("*, roadmap_months!inner(roadmap_year_id, roadmap_years!inner(roadmap_id))").execute().data
    roadmap_tasks = [t for t in all_tasks if t["roadmap_months"]["roadmap_years"]["roadmap_id"] == roadmap_id]

    total_tasks = len(roadmap_tasks)
    completed = sum(1 for t in roadmap_tasks if t["status"] == "completed")
    skipped = sum(1 for t in roadmap_tasks if t["status"] == "skipped")

    start_date = date.fromisoformat(start_date_str)
    days_elapsed = max(0, (date.today() - start_date).days + 1)
    expected_completed = min(days_elapsed, total_tasks)

    days_behind = max(0, expected_completed - completed)

    return {
        "total_tasks": total_tasks,
        "completed_tasks": completed,
        "skipped_tasks": skipped,
        "completion_percent": round((completed / total_tasks) * 100, 1) if total_tasks else 0.0,
        "days_behind": days_behind,
    }
