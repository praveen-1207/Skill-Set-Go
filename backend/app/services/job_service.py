"""
Orchestrates: fetch job postings (via adapter) -> extract skill profile ->
cache at the role level in Supabase (Rule 33: don't recompute per student).
"""

from app.db.supabase_client import get_service_client
from app.services.job_source_adapter import get_default_adapter, JobSourceAdapter
from app.services.skill_extractor import extract_skill_profile


def get_or_build_industry_profile(role_name: str, adapter: JobSourceAdapter | None = None, force_refresh: bool = False) -> dict:
    client = get_service_client()
    adapter = adapter or get_default_adapter()

    role_row = client.table("job_roles").select("*").eq("name", role_name).maybe_single().execute()
    role = role_row.data
    if not role:
        role = client.table("job_roles").insert({"name": role_name}).execute().data[0]

    role_id = role["id"]

    if not force_refresh:
        cached = client.table("industry_skills").select("*").eq("job_role_id", role_id).execute()
        if cached.data:
            return _format_profile(role_name, cached.data)

    postings = adapter.fetch_postings(role_name)
    if not postings:
        # No data available (adapter returned nothing) — return an empty,
        # honestly-labeled profile rather than fabricating skills.
        return {"role": role_name, "skills": [], "note": "No job data available for this role yet."}

    for p in postings:
        client.table("job_descriptions").insert({
            "job_role_id": role_id,
            "source": p.source,
            "source_url": p.source_url,
            "raw_text": p.raw_text,
        }).execute()

    profile = extract_skill_profile([p.raw_text for p in postings])

    for skill in profile:
        client.table("industry_skills").upsert({
            "job_role_id": role_id,
            "skill_name": skill["name"],
            "importance": skill["importance"],
            "source_count": skill["source_count"],
        }, on_conflict="job_role_id,skill_name").execute()

    return {"role": role_name, "skills": profile}


def _format_profile(role_name: str, rows: list[dict]) -> dict:
    skills = sorted(
        [{"name": r["skill_name"], "importance": float(r["importance"]), "source_count": r["source_count"]} for r in rows],
        key=lambda s: s["importance"],
        reverse=True,
    )
    return {"role": role_name, "skills": skills}
