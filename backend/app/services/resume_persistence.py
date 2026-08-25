"""
Persists resume extraction + evidence into the DB, and upserts
`student_skills` — the verified-skill source of truth that the Skill-Gap
Agent uses once a resume exists (replacing the curriculum-coverage proxy
from Phase 4).
"""

from app.db.supabase_client import get_service_client
from app.services.skill_evidence_service import build_skill_evidence_map, derive_proficiency


def persist_resume_extraction(resume_id: str, resume_structure: dict) -> None:
    client = get_service_client()
    client.table("resume_extractions").insert({
        "resume_id": resume_id,
        "skills": resume_structure["skills"],
        "projects": resume_structure["projects"],
        "certifications": resume_structure["certifications"],
        "experience": resume_structure["experience"],
        "education": resume_structure["education"],
    }).execute()

    for project in resume_structure["projects"]:
        client.table("projects").insert({
            "student_id": _get_resume_student_id(client, resume_id),
            "resume_id": resume_id,
            "name": project["name"],
            "technologies": project["technologies"],
            "description": project.get("description"),
        }).execute()

    for cert in resume_structure["certifications"]:
        client.table("certifications").insert({
            "student_id": _get_resume_student_id(client, resume_id),
            "resume_id": resume_id,
            "name": cert["name"],
            "provider": cert.get("provider"),
            "related_skills": cert.get("related_skills", []),
        }).execute()


def _get_resume_student_id(client, resume_id: str) -> str:
    row = client.table("resumes").select("student_id").eq("id", resume_id).maybe_single().execute()
    return row.data["student_id"]


def upsert_verified_skills(student_id: str, resume_structure: dict) -> dict[str, dict]:
    """
    Computes evidence-backed proficiency per skill and upserts into
    `skills` (lookup) + `student_skills` (+ `skill_evidence` rows).
    Returns { skill_name: { proficiency_level, confidence } } for the caller.
    """
    client = get_service_client()
    evidence_map = build_skill_evidence_map(resume_structure)
    result = {}

    for skill_name, evidence_list in evidence_map.items():
        proficiency, confidence = derive_proficiency(evidence_list)

        skill_row = client.table("skills").select("id").eq("name", skill_name).maybe_single().execute().data
        if not skill_row:
            skill_row = client.table("skills").insert({"name": skill_name}).execute().data[0]
        skill_id = skill_row["id"]

        existing = client.table("student_skills").select("id").eq("student_id", student_id).eq("skill_id", skill_id).maybe_single().execute().data
        if existing:
            student_skill_id = existing["id"]
            client.table("student_skills").update({
                "proficiency_level": proficiency,
                "confidence": confidence,
            }).eq("id", student_skill_id).execute()
        else:
            student_skill_id = client.table("student_skills").insert({
                "student_id": student_id,
                "skill_id": skill_id,
                "proficiency_level": proficiency,
                "confidence": confidence,
            }).execute().data[0]["id"]

        # Refresh evidence rows for this skill (simplest correct approach:
        # clear and re-insert on every resume upload, since a new resume
        # supersedes the old evidence for that skill).
        client.table("skill_evidence").delete().eq("student_skill_id", student_skill_id).execute()
        for evidence in evidence_list:
            client.table("skill_evidence").insert({
                "student_skill_id": student_skill_id,
                "source_type": evidence["source_type"],
                "description": evidence["description"],
                "strength": evidence["strength"],
            }).execute()

        result[skill_name] = {"proficiency_level": proficiency, "confidence": confidence}

    return result


def get_verified_skill_confidence(student_id: str) -> dict[str, float]:
    """{ skill_name_lower: confidence } — used by the Skill-Gap Agent."""
    client = get_service_client()
    rows = (
        client.table("student_skills")
        .select("confidence, skills!inner(name)")
        .eq("student_id", student_id)
        .execute()
        .data
    )
    return {r["skills"]["name"].lower(): float(r["confidence"]) for r in rows}
