from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.utils.error_handlers import register_error_handlers
from app.api import auth, profiles, roles
from app.api import jobs, curriculum, gap_analysis, roadmap, resumes, progress, courses

settings = get_settings()

app = FastAPI(
    title="Automated Student Skill-Gap & Curriculum Alignment Engine",
    version="1.0.0",
    description="Full pipeline: auth, onboarding, industry/curriculum analysis, roadmap generation, CrewAI agents, resume/skill-evidence analysis, job readiness, adaptive roadmap updates, and course recommendations.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_error_handlers(app)

API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(profiles.router, prefix=API_PREFIX)
app.include_router(roles.router, prefix=API_PREFIX)

# Phase 2+ stub routers — registered now so paths never shift later.
app.include_router(jobs.router, prefix=API_PREFIX)
app.include_router(curriculum.router, prefix=API_PREFIX)
app.include_router(gap_analysis.router, prefix=API_PREFIX)
app.include_router(roadmap.router, prefix=API_PREFIX)
app.include_router(resumes.router, prefix=API_PREFIX)
app.include_router(progress.router, prefix=API_PREFIX)
app.include_router(courses.router, prefix=API_PREFIX)


@app.get("/health", tags=["health"])
def health_check():
    return {"status": "ok", "environment": settings.ENVIRONMENT}
