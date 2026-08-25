"""
Curriculum (syllabus) upload, parsing, and industry-comparison endpoints
(Phase 2).
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File

from app.db.supabase_client import get_service_client, get_user_scoped_client
from app.schemas.curriculum import CurriculumUploadResponse, CurriculumGapResponse
from app.services.syllabus_parser import parse_syllabus
from app.services.job_service import get_or_build_industry_profile
from app.services.curriculum_comparator import compare_curriculum_to_industry
from app.utils.auth_dependency import get_current_user, AuthedUser

router = APIRouter(prefix="/curriculum", tags=["curriculum"])

MAX_FILE_SIZE_MB = 10
ALLOWED_CONTENT_TYPES = {"application/pdf"}


@router.post("/upload", response_model=CurriculumUploadResponse, status_code=201)
async def upload_syllabus(file: UploadFile = File(...), user: AuthedUser = Depends(get_current_user)):
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=422, detail={"error": {"code": "UNSUPPORTED_FILE_TYPE", "message": "Only PDF syllabi are supported."}})

    file_bytes = await file.read()
    if len(file_bytes) > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=422, detail={"error": {"code": "FILE_TOO_LARGE", "message": f"File exceeds {MAX_FILE_SIZE_MB}MB limit."}})

    user_scoped = get_user_scoped_client(user.access_token)
    storage_path = f"{user.user_id}/{uuid.uuid4()}_{file.filename}"
    try:
        user_scoped.storage.from_("syllabi").upload(storage_path, file_bytes, {"content-type": "application/pdf"})
    except Exception:
        raise HTTPException(status_code=502, detail={"error": {"code": "STORAGE_ERROR", "message": "Could not store the uploaded file."}})

    curriculum_row = user_scoped.table("curriculums").insert({
        "student_id": user.user_id,
        "source_filename": file.filename,
        "storage_path": storage_path,
        "status": "pending",
    }).execute().data[0]
    curriculum_id = curriculum_row["id"]

    try:
        subjects = parse_syllabus(file_bytes)
    except Exception:
        user_scoped.table("curriculums").update({"status": "failed"}).eq("id", curriculum_id).execute()
        raise HTTPException(status_code=422, detail={"error": {"code": "PARSE_FAILED", "message": "Could not read this PDF. Try a text-based (not scanned) syllabus."}})

    service_client = get_service_client()
    for subj in subjects:
        subj_row = service_client.table("curriculum_subjects").insert({
            "curriculum_id": curriculum_id,
            "subject_name": subj["subject_name"],
            "raw_excerpt": subj.get("raw_excerpt"),
        }).execute().data[0]
        for skill in subj["skills"]:
            service_client.table("curriculum_skills").insert({
                "curriculum_subject_id": subj_row["id"],
                "skill_name": skill["skill_name"],
                "coverage_level": skill["coverage_level"],
            }).execute()

    service_client.table("curriculums").update({"status": "parsed"}).eq("id", curriculum_id).execute()

    return CurriculumUploadResponse(curriculum_id=curriculum_id, status="parsed", subjects=subjects)


@router.get("/{curriculum_id}/gap", response_model=CurriculumGapResponse)
def get_curriculum_gap(curriculum_id: str, target_role: str, user: AuthedUser = Depends(get_current_user)):
    client = get_user_scoped_client(user.access_token)

    curriculum = client.table("curriculums").select("*").eq("id", curriculum_id).eq("student_id", user.user_id).maybe_single().execute()
    if not curriculum.data:
        raise HTTPException(status_code=404, detail={"error": {"code": "NOT_FOUND", "message": "Curriculum not found."}})

    subjects = client.table("curriculum_subjects").select("id").eq("curriculum_id", curriculum_id).execute().data
    subject_ids = [s["id"] for s in subjects]

    curriculum_skill_names: list[str] = []
    if subject_ids:
        skills_rows = client.table("curriculum_skills").select("skill_name").in_("curriculum_subject_id", subject_ids).execute().data
        curriculum_skill_names = [r["skill_name"] for r in skills_rows]

    industry_profile = get_or_build_industry_profile(target_role)
    comparison = compare_curriculum_to_industry(curriculum_skill_names, industry_profile["skills"])

    role_row = client.table("job_roles").select("id").eq("name", target_role).maybe_single().execute()
    if role_row.data:
        client.table("curriculum_gaps").insert({
            "student_id": user.user_id,
            "curriculum_id": curriculum_id,
            "job_role_id": role_row.data["id"],
            "alignment_percent": comparison["alignment_percent"],
            "covered_skills": comparison["covered_skills"],
            "partially_covered_skills": comparison["partially_covered_skills"],
            "missing_skills": comparison["missing_skills"],
        }).execute()

    return CurriculumGapResponse(curriculum_id=curriculum_id, job_role=target_role, **comparison)
