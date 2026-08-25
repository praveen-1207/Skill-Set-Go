"""
Resume upload, parsing, and skill-evidence analysis endpoints (Phase 5).
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File

from app.db.supabase_client import get_user_scoped_client
from app.schemas.resume import ResumeUploadResponse
from app.services.resume_parser import extract_text
from app.services.resume_extractor import extract_resume_structure
from app.services.resume_persistence import persist_resume_extraction, upsert_verified_skills
from app.agents.resume_agent import run_resume_agent
from app.utils.auth_dependency import get_current_user, AuthedUser

router = APIRouter(prefix="/resumes", tags=["resumes"])

MAX_FILE_SIZE_MB = 10
ALLOWED_TYPES = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
}


@router.post("/upload", response_model=ResumeUploadResponse, status_code=201)
async def upload_resume(file: UploadFile = File(...), user: AuthedUser = Depends(get_current_user)):
    file_type = ALLOWED_TYPES.get(file.content_type)
    if not file_type:
        raise HTTPException(status_code=422, detail={"error": {"code": "UNSUPPORTED_FILE_TYPE", "message": "Only PDF and DOCX resumes are supported."}})

    file_bytes = await file.read()
    if len(file_bytes) == 0:
        raise HTTPException(status_code=422, detail={"error": {"code": "EMPTY_FILE", "message": "The uploaded file is empty."}})
    if len(file_bytes) > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=422, detail={"error": {"code": "FILE_TOO_LARGE", "message": f"File exceeds {MAX_FILE_SIZE_MB}MB limit."}})

    client = get_user_scoped_client(user.access_token)
    storage_path = f"{user.user_id}/{uuid.uuid4()}_{file.filename}"
    try:
        client.storage.from_("resumes").upload(storage_path, file_bytes, {"content-type": file.content_type})
    except Exception:
        raise HTTPException(status_code=502, detail={"error": {"code": "STORAGE_ERROR", "message": "Could not store the uploaded file."}})

    resume_row = client.table("resumes").insert({
        "student_id": user.user_id,
        "source_filename": file.filename,
        "storage_path": storage_path,
        "file_type": file_type,
        "status": "pending",
    }).execute().data[0]
    resume_id = resume_row["id"]

    try:
        raw_text = extract_text(file_bytes, file_type)
        if not raw_text.strip():
            raise ValueError("No extractable text (likely a scanned/image-only document).")
        structure = extract_resume_structure(raw_text)
    except Exception:
        client.table("resumes").update({"status": "failed"}).eq("id", resume_id).execute()
        raise HTTPException(status_code=422, detail={"error": {"code": "PARSE_FAILED", "message": "Could not read this resume. Try a text-based (not scanned) PDF or DOCX."}})

    persist_resume_extraction(resume_id, structure)
    upsert_verified_skills(user.user_id, structure)

    agent_result = run_resume_agent(resume_id, structure)

    client.table("resumes").update({"status": "parsed"}).eq("id", resume_id).execute()

    return ResumeUploadResponse(
        resume_id=resume_id,
        status="parsed",
        skills=structure["skills"],
        projects=structure["projects"],
        certifications=structure["certifications"],
        experience=structure["experience"],
        education=structure["education"],
        unsupported_claims=agent_result.unsupported_claims,
    )


@router.get("/{resume_id}", response_model=ResumeUploadResponse)
def get_resume(resume_id: str, user: AuthedUser = Depends(get_current_user)):
    client = get_user_scoped_client(user.access_token)
    resume = client.table("resumes").select("*").eq("id", resume_id).eq("student_id", user.user_id).maybe_single().execute()
    if not resume.data:
        raise HTTPException(status_code=404, detail={"error": {"code": "NOT_FOUND", "message": "Resume not found."}})

    extraction = client.table("resume_extractions").select("*").eq("resume_id", resume_id).maybe_single().execute()
    if not extraction.data:
        raise HTTPException(status_code=404, detail={"error": {"code": "NOT_PARSED", "message": "Resume has not finished parsing."}})

    agent_result = run_resume_agent(resume_id, extraction.data)

    return ResumeUploadResponse(
        resume_id=resume_id,
        status=resume.data["status"],
        skills=extraction.data["skills"],
        projects=extraction.data["projects"],
        certifications=extraction.data["certifications"],
        experience=extraction.data["experience"],
        education=extraction.data["education"],
        unsupported_claims=agent_result.unsupported_claims,
    )
