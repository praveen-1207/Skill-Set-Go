# Backend — Skill-Gap Engine API

FastAPI service. See `/docs/API_CONTRACTS.md` at the repo root for endpoint
contracts and `AGENTS.md` in this folder for CrewAI agent responsibilities.

## Setup

Requires **Python 3.12+**.

```bash
cp .env.example .env        # fill in real Supabase + Gemini keys
python3 -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API docs (Swagger) available at `http://localhost:8000/docs` once running.

## Folder Guide

```
app/
  main.py            FastAPI app factory, router registration, CORS
  api/                One router file per domain area
  agents/             CrewAI agents (Phase 4+)
  services/           Deterministic business logic, LLM-facing services
  models/             Internal data representations
  schemas/            Pydantic request/response models
  db/                 Supabase client factory, migrations
  utils/              Shared helpers (roadmap horizon calc, error handlers)
```

## Phase 7 Endpoints Implemented

- `GET /api/v1/courses/recommendations`

## Testing

```bash
pytest -v
```

28 tests covering all deterministic services and agent fallback paths —
no live Supabase connection or LLM key required. See `SECURITY.md` for the
full security review and remaining hardening recommendations before
production.

## Deployment

```bash
docker build -t skillgap-backend .
docker run --env-file .env -p 8000:8000 skillgap-backend
```

Or use the root `docker-compose.yml` to run both backend and frontend
together. See `.github/workflows/ci.yml` for the CI pipeline (dependency
check + test suite + frontend build, run on every push/PR).

## Phase 6 Endpoints Implemented

- `GET  /api/v1/gap-analysis/readiness`
- `POST /api/v1/roadmap/{roadmap_id}/update-from-gap`
- `nudge_message` added to `GET /api/v1/roadmap/{roadmap_id}/progress`

Job Readiness Score and the adaptive roadmap updater both build on
Phase 5's verified skill data — upload a resume first to see them reflect
real evidence rather than the curriculum-coverage proxy.

## Phase 5 Endpoints Implemented

- `POST /api/v1/resumes/upload`
- `GET  /api/v1/resumes/{resume_id}`

Resume upload triggers evidence-backed skill scoring
(`services/skill_evidence_service.py`) — a skill only appears as
higher-than-`beginner` proficiency if it's demonstrated in a project,
job experience, or certification, never from being listed alone.

## Phase 4 Endpoints Implemented

- `GET  /api/v1/gap-analysis/agents/industry`
- `GET  /api/v1/gap-analysis/agents/skill-gap`
- `GET  /api/v1/gap-analysis/agents/curriculum`
- `GET  /api/v1/gap-analysis/agents/roadmap`
- `POST /api/v1/gap-analysis/run-crew`

Works fully without a Gemini key (deterministic fallback on every agent —
see `backend/AGENTS.md`). Set `GEMINI_API_KEY` in `.env` to enable the LLM
layer for must-have classification, plain-language commentary, and richer
task descriptions.

## Phase 3 Endpoints Implemented

- `POST  /api/v1/roadmap/generate`
- `GET   /api/v1/roadmap/{roadmap_id}/first-30-days`
- `PATCH /api/v1/roadmap/tasks/{task_id}`
- `GET   /api/v1/roadmap/{roadmap_id}/progress`

Roadmap prioritization is curriculum-aware: skills that are both
industry-important AND missing from the student's uploaded curriculum are
scheduled first. See `services/roadmap_service.py` for the deterministic
scheduling algorithm.

## Phase 2 Endpoints Implemented

- `GET  /api/v1/jobs/industry-profile`
- `POST /api/v1/curriculum/upload`
- `GET  /api/v1/curriculum/{curriculum_id}/gap`

⚠️ **Job data sourcing**: `services/job_source_adapter.py` uses a
`ManualSeedAdapter` by default (curated, offline, zero ToS risk). A
`GenericHTMLAdapter` is included for sources you're permitted to scrape
(checks `robots.txt` first) — do not point it at job boards whose Terms of
Service prohibit scraping (LinkedIn, Indeed, Naukri, etc.). Swap in a
licensed job-data API by adding a new adapter class.

## Phase 1 Endpoints Implemented

- `POST /api/v1/auth/signup`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/logout`
- `POST /api/v1/auth/forgot-password`
- `GET  /api/v1/auth/session`
- `GET  /api/v1/profiles/me`
- `PUT  /api/v1/profiles/me`
- `GET  /api/v1/roles`
- `POST /api/v1/roles/custom`

All other routers (`jobs`, `curriculum`, `gap_analysis`, `roadmap`,
`resumes`, `progress`) are registered as empty stubs so URLs/paths are
stable for the frontend, and are filled in during their respective phase.
