# Architecture — Phase 1

## 1. High-Level Flow (Phase 1 scope)

```
Student
  → Sign Up / Login (Supabase Auth)
  → Onboarding (profile incomplete? → collect basic info)
  → Academic Year Selection
      1st year → 3-year roadmap horizon
      2nd year → 2-year roadmap horizon
      3rd year → 1-year roadmap horizon
      4th year → placement-readiness horizon
  → Target Domain / Job Role selection
  → Dashboard (shell — populated fully in later phases)
```

## 2. System Diagram

```
┌─────────────┐      HTTPS       ┌──────────────────┐      SQL/RLS     ┌────────────┐
│   React SPA │ ───────────────► │  FastAPI Backend │ ───────────────► │  Supabase  │
│  (Tailwind) │ ◄─────────────── │  (Pydantic v2)   │ ◄─────────────── │  Postgres  │
└─────────────┘      JSON        └──────────────────┘                  └────────────┘
       │                                  │
       │  Supabase Auth (JWT)             │  Supabase Storage
       ▼                                  ▼
  Session/Token                    Resume / Syllabus files
```

- The frontend authenticates directly against **Supabase Auth** and receives
  a JWT.
- The JWT is sent as a `Authorization: Bearer <token>` header to the FastAPI
  backend.
- FastAPI verifies the JWT (via Supabase's JWKS / shared secret) and uses the
  authenticated user's ID for all row-level-secured queries.
- The backend never uses the Supabase **service role key** except for
  trusted server-side operations (e.g. background jobs); all student-facing
  reads/writes go through RLS-scoped clients.

## 3. Backend Module Responsibilities (Phase 1)

| Module                     | Responsibility                                      |
|----------------------------|------------------------------------------------------|
| `api/auth.py`              | Signup, login, logout, password reset, session check |
| `api/profiles.py`          | Get/update profile, onboarding completion check       |
| `db/supabase_client.py`    | Supabase client factory (anon + service role)         |
| `models/`                  | ORM-adjacent representations (if needed)              |
| `schemas/`                 | Pydantic request/response models                      |
| `utils/roadmap_horizon.py` | Pure function: academic year → roadmap length         |

Later phases add `agents/`, `services/`, and the remaining `api/*` routers
(`jobs.py`, `curriculum.py`, `gap_analysis.py`, `roadmap.py`, `resumes.py`,
`progress.py`) — see the master spec for full detail. Those are stubbed as
empty routers now so the app boots cleanly and URLs are stable.

## 4. Frontend Pages (Phase 1)

| Route          | Purpose                                   |
|----------------|--------------------------------------------|
| `/`            | Landing page                              |
| `/login`       | Login                                     |
| `/register`    | Sign up                                   |
| `/onboarding`  | Basic profile + academic year + target role |
| `/dashboard`   | Dashboard shell (profile summary + placeholders for later phases) |

## 5a. Phase 2 — Industry & Curriculum Analysis

### Industry skill data — sourcing decision
Job boards (LinkedIn, Indeed, Naukri, etc.) prohibit scraping in their ToS,
and scraping risks IP blocks. Phase 2 uses an **adapter pattern**
(`services/job_source_adapter.py`) so the data source is swappable without
touching the rest of the pipeline:

- `ManualSeedAdapter` — curated skill text per role, zero legal risk, used
  as the default.
- `GenericHTMLAdapter` — fetches a single URL's visible text, checks
  `robots.txt` first, and fails closed (returns nothing) if disallowed or
  unreachable. Only point this at sources you have the right to scrape
  (a company's own careers page, a licensed data source, a public API).
- To integrate a real, licensed job-data API: add a new adapter class
  implementing `fetch_postings(role_name) -> list[JobPosting]`.

### Pipeline
```
Adapter.fetch_postings(role)
  → skill_extractor.extract_skill_profile(texts)     (deterministic keyword/frequency scoring)
  → skill_normalizer.normalize_skill(...)             (collapses aliases, e.g. Postgres → PostgreSQL)
  → cached in `industry_skills` table (role-level, reused across students)
```

### Curriculum pipeline
```
Student uploads syllabus PDF → Supabase Storage (private, student-scoped)
  → syllabus_parser.extract_text_from_pdf()           (pypdf)
  → syllabus_parser.extract_subjects()                (rule-based subject-line detection)
  → syllabus_parser.map_subjects_to_skills()           (rule-based subject → skill table)
  → stored in curriculum_subjects / curriculum_skills
  → curriculum_comparator.compare_curriculum_to_industry()
      (importance-weighted alignment %, not a flat skill count)
  → stored in curriculum_gaps for the dashboard/curriculum page
```

Both subject detection and skill mapping are deterministic/rule-based in
Phase 2 (Rule 29: hallucination control). Phase 4's Curriculum Agent will
wrap these with an LLM for nuance (e.g. partial coverage), but the
comparison math stays in backend code either way.

### New endpoints (Phase 2)
- `GET  /api/v1/jobs/industry-profile?role=...`
- `POST /api/v1/curriculum/upload` (multipart PDF)
- `GET  /api/v1/curriculum/{curriculum_id}/gap?target_role=...`

### New frontend page
- `/curriculum` — upload syllabus, view extracted subjects/skills, compare to industry.

## 5b. Phase 3 — Roadmap Generation & Progress Tracking

### Prioritization rule (product decision)
A skill is scheduled earlier when it is **both industry-important AND a
curriculum gap** (not taught by the student's college). Industry-important
skills the curriculum already covers still appear, but later and lighter
(reinforcement, half the day-allocation) — see
`roadmap_service._priority_label` / `_duration_days_for`.

### Generation pipeline
```
profile (target_role, roadmap_horizon_yrs)
  → job_service.get_or_build_industry_profile(role)      (cached industry skills)
  → curriculum_comparator.compare_curriculum_to_industry() (if a curriculum_id is supplied)
  → roadmap_service.build_skill_blocks()                  (priority + difficulty + duration per skill)
  → roadmap_service.schedule_blocks()                     (sequential day-by-day scheduling, trims lowest priority first if the horizon is too short)
  → roadmap_service.group_into_calendar()                 (day -> week -> month -> year, fixed 7-day weeks / 4-week months)
  → roadmap_persistence.persist_roadmap()                 (writes roadmaps/roadmap_years/roadmap_months/roadmap_tasks)
```

Calling `/roadmap/generate` again for the same role marks the previous
roadmap `superseded` rather than deleting it — completed task history is
preserved (Rule 16), and Phase 6's adaptive-update engine will later do a
smarter merge instead of a full regenerate.

### Progress tracking
`roadmap_persistence.compute_progress()` compares `days_elapsed` (since
`roadmaps.start_date`) against actually-completed task count to produce a
`days_behind` figure. This is the same deterministic calculation the
Phase 6 nudge system will reuse — no new logic needed there, just a UI
trigger on top of this number.

### New endpoints (Phase 3)
- `POST  /api/v1/roadmap/generate`
- `GET   /api/v1/roadmap/{roadmap_id}/first-30-days`
- `PATCH /api/v1/roadmap/tasks/{task_id}` (status update)
- `GET   /api/v1/roadmap/{roadmap_id}/progress`

### New frontend page
- `/roadmap` — generate roadmap, view first 30 days, mark tasks pending/in-progress/completed/skipped, see completion % and days-behind.

## 5c. Phase 4 — CrewAI Agents

Each agent wraps a Phase 2/3 deterministic service and adds one bounded
piece of LLM-derived nuance on top — never replacing the underlying
calculation (Rule 29/30). **All four work with no LLM key configured** by
falling back to their deterministic output, so nothing in the product
breaks before `GEMINI_API_KEY` is set.

| Agent | Deterministic base | What the LLM adds |
|---|---|---|
| Industry Skill Analyst | `job_service` + `skill_extractor` | must-have vs nice-to-have classification per skill |
| Student Skill-Gap Analyzer | pure backend math (gap score formula) | *(none — kept fully deterministic; see note below)* |
| Curriculum Alignment Analyzer | `curriculum_comparator` | 2-3 sentence plain-language commentary |
| Roadmap / Learning Planner | `roadmap_service` | richer per-skill "day 1" task descriptions |

**Skill-Gap Analyzer note**: gap scoring is explicitly called out in the
spec as business-critical math, so it's kept 100% deterministic even when
an LLM is available — no LLM call happens for this agent at all.

**Phase 4 limitation (by design)**: "verified student skills" should come
from resume + skill-evidence analysis (Phase 5). Until then, the Gap
Analyzer uses **curriculum coverage** as a proxy signal — `coverage_level`
medium/high counts as matched, low as partial, absent as missing. This is
labeled via the `note` and `source` fields in the response and gets
superseded by real evidence-based scoring in Phase 5.

**Malformed LLM output handling**: every LLM call is wrapped in a
try/parse block. If the response isn't valid JSON or references a skill
not in the input set, the agent silently falls back to the deterministic
result for that call rather than trusting unstructured text (Rule 29).
`source` in the response always tells you which path was taken
(`deterministic`, `llm_refined`, `deterministic_fallback_llm_parse_error`, etc).

### Dependency note
`crewai` and `supabase-py` have a conflicting `httpx` pin (crewai wants
`~0.28.1`, supabase wants `<0.28`). `httpx==0.27.2` is pinned in
`requirements.txt` and verified to work with both at runtime — `pip` will
print a resolver warning about this, which is safe to ignore unless either
package makes a breaking change.

### New endpoints (Phase 4)
- `GET  /api/v1/gap-analysis/agents/industry?role=...` (individual, testing)
- `GET  /api/v1/gap-analysis/agents/skill-gap?curriculum_id=...` (individual, testing)
- `GET  /api/v1/gap-analysis/agents/curriculum?curriculum_id=...` (individual, testing)
- `GET  /api/v1/gap-analysis/agents/roadmap?skills=A,B,C` (individual, testing)
- `POST /api/v1/gap-analysis/run-crew?curriculum_id=...` (combined pipeline, normal use)

## 5d. Phase 5 — Resume Upload, Parsing & Skill Evidence

### Pipeline
```
Resume upload (PDF/DOCX) → Supabase Storage (private, student-scoped)
  → resume_parser.extract_text()                     (pypdf / python-docx)
  → resume_extractor.extract_resume_structure()       (rule-based section detection: skills/projects/certs/experience/education)
  → skill_evidence_service.build_skill_evidence_map()  (counts evidence sources per skill — Rule 13)
  → skill_evidence_service.derive_proficiency()        (evidence count -> beginner/basic/intermediate/advanced, deterministic)
  → resume_agent.run_resume_agent()                    (LLM writes specific "weak evidence" flags; deterministic fallback)
  → resume_persistence.upsert_verified_skills()        (writes student_skills + skill_evidence, becomes the new
                                                         source of truth for the Skill-Gap Agent)
```

### Anti-keyword-matching principle (Rule 13)
A skill appearing only in the flat "Skills" section counts as **zero**
evidence and derives to `beginner` proficiency. A skill demonstrated in a
project, job experience, or certification counts as one evidence source
each; 3+ sources derives to `advanced`. This is why "Python — Advanced"
listed once with no supporting project still shows as low-confidence: the
extractor never treats a listed claim as evidence of itself.

### Skill-Gap Agent update
The Phase 4 curriculum-coverage proxy is now the **fallback** — resume
evidence (`verified_skill_confidence`) takes priority for any skill the
resume actually covers. `source` in the response tells you which was used
(`resume_evidence_verified` vs `deterministic_curriculum_proxy`).

### New endpoints (Phase 5)
- `POST /api/v1/resumes/upload` (multipart, PDF or DOCX)
- `GET  /api/v1/resumes/{resume_id}`

## 5e. Phase 6 — Adaptive Roadmap Updates, Job Readiness, Nudges

### Job Readiness Score
Deterministic composite (`services/job_readiness_service.py`):
`0.6 × importance-weighted skill coverage + 0.3 × roadmap completion % + evidence bonus (max +10 for projects/certifications)`.
Always returned with an explicit `note` stating it's an internal
indicator, not an employment guarantee (Rule 15).

### Adaptive roadmap update (Rule 16)
`services/roadmap_updater.py` re-runs the Skill-Gap Agent and, for any
skill now `matched` via resume evidence, marks that skill's remaining
**pending** roadmap tasks as `skipped` — never touches already-`completed`
tasks and never triggers a full regenerate. This is the lightweight path;
`POST /roadmap/generate` is still available for a full regenerate if the
student wants to start over.

### Nudge system (Rule 17)
`services/nudge_service.py` turns the existing `days_behind` figure
(unchanged from Phase 3's `compute_progress`) into a short message with a
concrete next action, surfaced via `nudge_message` in the
`/roadmap/{id}/progress` response. Returns `null` when on track — the
system never nags a student who's up to date.

### New endpoints (Phase 6)
- `GET  /api/v1/gap-analysis/readiness?roadmap_id=...`
- `POST /api/v1/roadmap/{roadmap_id}/update-from-gap`
- `nudge_message` field added to `GET /roadmap/{roadmap_id}/progress`

## 5f. Phase 7 — Polish

- **Course recommendations** (`services/course_service.py`): a small curated
  catalog of stable, real homepages/documentation entry points (Rule 9 —
  never invent specific course URLs). `GET /api/v1/courses/recommendations?skills=A,B`.
- **Frontend pages completed**: `/skill-gap` (dedicated view with course
  links), `/profile` (view/edit), shared `NavBar` across all authenticated
  pages.
- **Security review**: see `backend/SECURITY.md` for implemented controls
  and known gaps to close before production.
- **Testing**: `backend/tests/` — 28 tests covering every deterministic
  service and agent fallback path (skill normalization, curriculum
  comparison, roadmap scheduling, resume evidence scoring, skill-gap
  agent, job readiness, nudges). Run via `pytest` from `backend/`.
- **Deployment**: `backend/Dockerfile`, `frontend/Dockerfile` (multi-stage,
  served via nginx with SPA fallback routing), root `docker-compose.yml`
  for local full-stack dev, and `.github/workflows/ci.yml` running
  `pip check` + `pytest` + a frontend production build on every push/PR.

## 5. Full Phase Plan (for context)

1. Auth + Profile + Academic Year + Target Role + Basic Dashboard
2. Industry skill analysis, curriculum input & extraction, curriculum vs industry comparison
3. Personalized multi-year roadmap + 30-day plan + progress tracking
4. CrewAI agents (Industry, Gap, Curriculum, Roadmap)
5. Resume upload, parsing, skill evidence analysis
6. Adaptive roadmap updates, job readiness score, nudge system
7. Polish: UI/UX, security hardening, performance, testing, deployment

**All 7 phases are now implemented.** See `backend/SECURITY.md` for
recommended hardening before a real production launch (rate limiting,
malware scanning on uploads, secrets rotation policy, etc. — these require
infrastructure decisions beyond what a code scaffold can decide for you).

## 6. Key Design Principles Carried Through All Phases

- **No hallucinated data**: all AI outputs validated against Pydantic schemas.
- **Deterministic scoring in backend code**, not the LLM.
- **One responsibility per agent** (introduced in Phase 4).
- **Cache role-level industry analysis** — don't recompute per-student.
- **RLS everywhere** — students only ever see their own rows.
