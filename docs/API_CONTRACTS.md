# API Contracts — Phase 1

Base URL: `/api/v1`
Auth: `Authorization: Bearer <supabase_jwt>` on all routes except signup/login.

## Auth

### `POST /auth/signup`
Request:
```json
{ "email": "student@example.com", "password": "••••••••", "full_name": "Asha Rao" }
```
Response `201`:
```json
{ "user_id": "uuid", "email": "student@example.com" }
```

### `POST /auth/login`
Request:
```json
{ "email": "student@example.com", "password": "••••••••" }
```
Response `200`:
```json
{ "access_token": "jwt", "refresh_token": "jwt", "user_id": "uuid" }
```

### `POST /auth/logout`
Response `204`.

### `POST /auth/forgot-password`
Request: `{ "email": "student@example.com" }`
Response `200`: `{ "message": "Reset email sent" }`

### `GET /auth/session`
Response `200`:
```json
{ "authenticated": true, "user_id": "uuid", "onboarding_complete": false }
```

## Profile

### `GET /profiles/me`
Response `200`:
```json
{
  "id": "uuid",
  "full_name": "Asha Rao",
  "college_name": "IIT X",
  "department": "CSE",
  "current_year": "2nd",
  "graduation_year": 2028,
  "target_role": "Backend Developer",
  "roadmap_horizon_yrs": 2,
  "onboarding_complete": true
}
```

### `PUT /profiles/me`
Request (partial allowed):
```json
{
  "full_name": "Asha Rao",
  "college_name": "IIT X",
  "department": "CSE",
  "current_year": "2nd",
  "graduation_year": 2028,
  "target_role": "Backend Developer"
}
```
Response `200`: updated profile object (as above). Server computes
`roadmap_horizon_yrs` and sets `onboarding_complete = true` once all
required fields are present — client never sets these two fields directly.

## Target Roles

### `GET /roles`
Query params: `?q=search_term` (optional)
Response `200`:
```json
{ "roles": [ { "id": "uuid", "name": "AI / Machine Learning", "category": "AI/ML" } ] }
```

### `POST /roles/custom`
Request: `{ "name": "Generative AI Engineer" }`
Response `201`: `{ "id": "uuid", "name": "Generative AI Engineer", "is_custom": true }`

## Industry (Phase 2)

### `GET /jobs/industry-profile?role=Backend Developer&refresh=false`
Response `200`:
```json
{
  "role": "Backend Developer",
  "skills": [
    { "name": "Python", "importance": 0.95, "source_count": 3 },
    { "name": "PostgreSQL", "importance": 0.8, "source_count": 2 }
  ]
}
```
`refresh=true` bypasses the role-level cache and re-fetches from the
configured job source adapter. If no data is available for a role, returns
`{ "role": "...", "skills": [], "note": "No job data available for this role yet." }`
rather than fabricating a profile.

## Curriculum (Phase 2)

### `POST /curriculum/upload` (multipart/form-data, field name `file`)
Only `application/pdf`, max 10MB.

Response `201`:
```json
{
  "curriculum_id": "uuid",
  "status": "parsed",
  "subjects": [
    {
      "subject_name": "Dbms",
      "raw_excerpt": "DBMS - Unit 3",
      "skills": [
        { "skill_name": "SQL", "coverage_level": "medium" },
        { "skill_name": "Database Concepts", "coverage_level": "medium" }
      ]
    }
  ]
}
```

Errors: `UNSUPPORTED_FILE_TYPE` (422), `FILE_TOO_LARGE` (422), `PARSE_FAILED`
(422, e.g. scanned/image-only PDF), `STORAGE_ERROR` (502).

### `GET /curriculum/{curriculum_id}/gap?target_role=Backend Developer`
Response `200`:
```json
{
  "curriculum_id": "uuid",
  "job_role": "Backend Developer",
  "alignment_percent": 42.5,
  "covered_skills": ["SQL"],
  "partially_covered_skills": [],
  "missing_skills": ["Python", "Docker", "REST APIs", "AWS"]
}
```
`alignment_percent` is importance-weighted (a missing high-importance skill
hurts more than a missing minor one), not a flat covered/total skill count.

## Roadmap (Phase 3)

### `POST /roadmap/generate`
Request:
```json
{ "curriculum_id": "uuid or omitted" }
```
If `curriculum_id` is omitted, every industry skill is treated as a gap
(no curriculum data to compare against yet). Uses the student's profile
`target_role` and `roadmap_horizon_yrs` automatically.

Response `201`:
```json
{
  "roadmap_id": "uuid",
  "target_role": "Backend Developer",
  "horizon_years": 2,
  "total_tasks": 340,
  "first_30_days": [
    {
      "id": "uuid",
      "day_number": 1,
      "week_number": 1,
      "skill_name": "Python",
      "topic": "Python — Introduction",
      "description": "Learn the fundamentals of Python.",
      "duration_minutes": 60,
      "difficulty": "hard",
      "priority": "critical",
      "project_task": null,
      "status": "pending",
      "completed_at": null
    }
  ]
}
```
Regenerating for the same role supersedes the previous active roadmap
(preserved, not deleted) rather than merging — see `ARCHITECTURE.md`.

### `GET /roadmap/{roadmap_id}/first-30-days`
Response `200`: array of task objects (same shape as `first_30_days` above).

### `PATCH /roadmap/tasks/{task_id}`
Request: `{ "status": "completed" }` (`pending` | `in_progress` | `completed` | `skipped`)
Response `200`: the updated task object.

### `GET /roadmap/{roadmap_id}/progress`
Response `200`:
```json
{
  "roadmap_id": "uuid",
  "total_tasks": 340,
  "completed_tasks": 12,
  "skipped_tasks": 1,
  "completion_percent": 3.5,
  "days_behind": 2
}
```
`days_behind` compares elapsed calendar days since `roadmaps.start_date`
against actually-completed tasks — the same number Phase 6's nudge system
will surface as "You are N days behind your roadmap."

## Gap Analysis / Agents (Phase 4)

All agents fall back to deterministic output if no `GEMINI_API_KEY` is
configured — check the `source` field in any response to see which path
was used (`deterministic` vs `llm_refined`/`llm_enriched`/`llm_commentary`).

### `GET /gap-analysis/agents/industry?role=Backend Developer`
Response `200`:
```json
{
  "role": "Backend Developer",
  "skills": [{ "name": "Python", "importance": 0.95, "must_have": true }],
  "source": "deterministic"
}
```

### `GET /gap-analysis/agents/skill-gap?curriculum_id=uuid`
Response `200`:
```json
{
  "target_role": "Backend Developer",
  "matched_skills": ["PostgreSQL"],
  "partial_skills": ["Python"],
  "missing_skills": ["Docker"],
  "items": [
    { "name": "Docker", "status": "missing", "industry_importance": 0.7, "gap_score": 0.7, "priority": "critical" }
  ],
  "note": "Based on curriculum coverage as a proxy for known skills — upload a resume once that feature is available for evidence-verified proficiency.",
  "source": "deterministic_curriculum_proxy"
}
```

### `GET /gap-analysis/agents/curriculum?curriculum_id=uuid`
Response `200`: same shape as `GET /curriculum/{id}/gap` (Phase 2) plus
an optional `commentary` string and a `source` field.

### `GET /gap-analysis/agents/roadmap?skills=Docker,AWS`
Response `200`:
```json
{
  "target_role": "Backend Developer",
  "total_tasks": 2,
  "enrichments": [{ "skill_name": "Docker", "enriched_description": "..." }],
  "source": "deterministic"
}
```

### `POST /gap-analysis/run-crew?curriculum_id=uuid`
Runs all four agents in sequence and returns their combined output:
```json
{
  "industry": { "...": "IndustryAgentOutput" },
  "skill_gap": { "...": "SkillGapAgentOutput" },
  "curriculum": { "...": "CurriculumAgentOutput" },
  "roadmap_enrichment": { "...": "RoadmapAgentOutput" }
}
```

## Resumes (Phase 5)

### `POST /resumes/upload` (multipart/form-data, field name `file`)
Accepts `application/pdf` or `.docx`, max 10MB.

Response `201`:
```json
{
  "resume_id": "uuid",
  "status": "parsed",
  "skills": [{ "name": "Python", "claimed_level": null }],
  "projects": [{ "name": "E-commerce API", "technologies": ["Python", "Docker"], "description": "..." }],
  "certifications": [{ "name": "AWS Certified Cloud Practitioner", "provider": "Amazon", "related_skills": ["AWS"] }],
  "experience": [{ "role": "Backend Intern", "organization": "TechCorp", "technologies": ["Python", "Docker"], "duration": null }],
  "education": ["B.Tech Computer Science, XYZ University, 2026"],
  "unsupported_claims": [
    "JavaScript is listed but has no supporting project, experience, or certification evidence."
  ]
}
```
Errors: `UNSUPPORTED_FILE_TYPE`, `EMPTY_FILE`, `FILE_TOO_LARGE`, `PARSE_FAILED` (422), `STORAGE_ERROR` (502).

Uploading a resume automatically upserts `student_skills` with
evidence-derived proficiency — this becomes the new source of truth for
the Skill-Gap Agent (see Phase 4 docs), superseding the curriculum proxy
for any skill the resume covers.

### `GET /resumes/{resume_id}`
Response `200`: same shape as the upload response, re-read from storage.

## Job Readiness & Adaptive Roadmap (Phase 6)

### `GET /gap-analysis/readiness?roadmap_id=uuid`
Response `200`:
```json
{
  "score": 62.4,
  "strong_skills": ["Python", "Git"],
  "needs_improvement_skills": ["Docker"],
  "missing_skills": ["AWS", "Kubernetes"],
  "note": "This is an internal readiness indicator based on your skills, roadmap progress, and demonstrated evidence — not a guarantee of employment outcomes."
}
```
`roadmap_id` is optional; omitting it scores skills/evidence only (roadmap
progress component treated as 0).

### `POST /roadmap/{roadmap_id}/update-from-gap`
Re-evaluates skill gaps using the latest resume evidence and auto-skips
pending roadmap tasks for now-well-covered skills. Preserves completed
tasks and doesn't touch other skills.

Response `200`:
```json
{ "roadmap_id": "uuid", "skipped_task_count": 4, "affected_skills": ["Python"] }
```

### `GET /roadmap/{roadmap_id}/progress` (updated in Phase 6)
Now includes `nudge_message` (string or `null`):
```json
{
  "roadmap_id": "uuid",
  "total_tasks": 340,
  "completed_tasks": 12,
  "skipped_tasks": 5,
  "completion_percent": 3.5,
  "days_behind": 2,
  "nudge_message": "You are 2 days behind your roadmap. Complete 'Docker — Introduction' to catch up."
}
```

## Course Recommendations (Phase 7)

### `GET /courses/recommendations?skills=Python,Docker`
Response `200`:
```json
{
  "Python": [{ "title": "Official Python Documentation", "provider": "python.org", "url": "https://docs.python.org/3/", "free": true }],
  "Docker": [{ "title": "Docker Get Started Guide", "provider": "Docker", "url": "https://docs.docker.com/get-started/", "free": true }]
}
```
Only stable, real, verified homepage/documentation URLs are ever returned
(no invented specific-course links) — see Rule 9 and `SECURITY.md`.

## Error Format (all endpoints)

```json
{ "error": { "code": "VALIDATION_ERROR", "message": "current_year must be one of 1st,2nd,3rd,4th" } }
```

No raw stack traces are ever returned to the client (see backend
`utils/error_handlers.py`).
