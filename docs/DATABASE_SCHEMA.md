# Database Schema

Supabase Postgres. All tables use `uuid` primary keys, `created_at` /
`updated_at` timestamps, and Row Level Security (RLS) scoped to
`auth.uid()`.

## Phase 1 Tables (implemented now)

### `profiles`
Extends Supabase `auth.users` with student-specific data.

| Column              | Type      | Notes                                   |
|---------------------|-----------|------------------------------------------|
| id                  | uuid PK   | = `auth.users.id`                        |
| full_name           | text      |                                           |
| college_name        | text      |                                           |
| department          | text      |                                           |
| current_year        | text      | enum: `1st`,`2nd`,`3rd`,`4th`             |
| graduation_year     | int       |                                           |
| target_role         | text      | free text or category                    |
| roadmap_horizon_yrs | int       | derived from `current_year`               |
| onboarding_complete | boolean   | default `false`                          |
| created_at          | timestamptz |                                         |
| updated_at          | timestamptz |                                         |

RLS: `id = auth.uid()` for select/update/insert.

### `target_roles`
Lookup table of predefined domains (AI/ML, Full Stack, DevOps, etc.) plus
support for custom student-entered roles.

| Column      | Type    | Notes                        |
|-------------|---------|-------------------------------|
| id          | uuid PK |                               |
| name        | text    | unique                        |
| category    | text    | e.g. "AI/ML", "Web", "Cloud"  |
| is_custom   | boolean | true if user-submitted        |

RLS: publicly readable; inserts restricted to authenticated users (for
custom roles).

## Phase 2 Tables (implemented now)

### `job_roles`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| name | text unique | normalized role name |

### `job_descriptions`
Raw text cache of postings fetched by a job source adapter.

| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| job_role_id | uuid FK → job_roles | |
| source | text | adapter name, e.g. `manual_seed`, `generic_html` |
| source_url | text nullable | |
| raw_text | text | |

### `industry_skills`
Cached, role-level skill profile — reused across all students targeting
the same role (Rule 33).

| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| job_role_id | uuid FK → job_roles | |
| skill_name | text | normalized |
| importance | numeric 0–1 | |
| source_count | int | # postings mentioning it |

RLS: publicly readable; writes are backend-only (service role).

### `curriculums`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| student_id | uuid FK → auth.users | |
| source_filename | text | |
| storage_path | text | path in the private `syllabi` storage bucket |
| status | text | `pending` \| `parsed` \| `failed` |

RLS: student owns their rows fully (select/insert/update/delete).

### `curriculum_subjects`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| curriculum_id | uuid FK → curriculums | |
| subject_name | text | |
| raw_excerpt | text | source snippet, for transparency |

### `curriculum_skills`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| curriculum_subject_id | uuid FK → curriculum_subjects | |
| skill_name | text | normalized |
| coverage_level | text | `low` \| `medium` \| `high` |

### `curriculum_gaps`
Stored result of comparing one curriculum against one target role.

| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| student_id | uuid FK → auth.users | |
| curriculum_id | uuid FK → curriculums | |
| job_role_id | uuid FK → job_roles | |
| alignment_percent | numeric 0–100 | importance-weighted |
| covered_skills / partially_covered_skills / missing_skills | jsonb arrays | |

### Storage: `syllabi` bucket
Private bucket. Policy restricts read/write to `storage.foldername(name)[1] = auth.uid()`,
i.e. each student can only touch files under their own `{user_id}/...` folder.

## Tables Introduced in Later Phases (reserved names, not built yet)

`notifications` — reserved for a future notification/email delivery
system; not required by any implemented feature yet.

## Phase 5 Tables (implemented now)

### `resumes`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| student_id | uuid FK → auth.users | |
| source_filename | text | |
| storage_path | text | path in private `resumes` bucket |
| file_type | text | `pdf` \| `docx` |
| status | text | `pending` \| `parsed` \| `failed` |

### `resume_extractions`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| resume_id | uuid FK → resumes | |
| skills / projects / certifications / experience / education | jsonb | structured extraction output |

### `skills`
Global lookup table of canonical skill names (publicly readable).

### `student_skills`
The verified-proficiency source of truth once a resume exists.

| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| student_id | uuid FK → auth.users | |
| skill_id | uuid FK → skills | |
| proficiency_level | text | `beginner` \| `basic` \| `intermediate` \| `advanced` |
| confidence | numeric 0–1 | |

### `skill_evidence`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| student_skill_id | uuid FK → student_skills | |
| source_type | text | `resume_project` \| `resume_experience` \| `certification` \| `roadmap_task` \| `course_completion` |
| description | text | |
| strength | text | `weak` \| `moderate` \| `strong` |

Re-derived (cleared and re-inserted) on every new resume upload for a
given skill, since a new resume supersedes prior evidence for that skill.

### `projects` / `certifications`
Structured, queryable versions of resume-extracted projects and
certifications (student-owned, RLS-protected).

### Storage: `resumes` bucket
Private, per-student-folder policy — same pattern as the `syllabi` bucket
from Phase 2.

## Phase 6 additions

### `roadmaps.resume_prompt_threshold_percent`
New column (default 25) — configurable completion-% milestone at which the
product should prompt the student to upload a resume (Rule 11: "the
milestone should be configurable rather than permanently hardcoded to
exactly one academic year").

### Note on `skill_gaps`, `courses`, `student_progress` (spec table names not persisted as-is)
The original spec suggested dedicated `skill_gaps`, `courses`, and
`student_progress` tables. In the implementation:
- **Skill gap results** are computed on-demand by the Skill-Gap Agent from
  `industry_skills` + `student_skills`/`curriculum_skills` rather than
  cached in their own table — they change too often (every resume upload)
  to be worth persisting, and computing them is cheap.
- **Courses** are served from a curated in-code catalog
  (`services/course_service.py`) rather than a DB table, since the set of
  verified-URL resources is small and hand-maintained (Rule 9 — no
  invented URLs). A real `courses` table would make sense once you wire
  this up to a real catalog API.
- **Student progress** is computed on-demand from `roadmap_tasks` status
  counts (`roadmap_persistence.compute_progress`) rather than a separately
  maintained table, avoiding a second source of truth that could drift
  from the actual task statuses.

If your team wants these as first-class cached tables (e.g. for
historical trend charts), that's a reasonable Phase 8+ addition — the
current approach optimizes for correctness/simplicity over query speed at
the data volumes this product would see per student.

## Phase 3 Tables (implemented now)

### `roadmaps`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| student_id | uuid FK → auth.users | |
| target_role | text | |
| horizon_years | int | from profile at generation time |
| start_date | date | defaults to generation date |
| source_curriculum_id | uuid FK → curriculums, nullable | |
| status | text | `active` \| `superseded` |

Only one `active` roadmap per (student, target_role) at a time; regenerating
supersedes the previous one rather than deleting it (history preserved).

### `roadmap_years`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| roadmap_id | uuid FK → roadmaps | |
| year_number | int | 1-indexed |
| theme | text | e.g. "Foundations", "Placement Prep" |

### `roadmap_months`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| roadmap_year_id | uuid FK → roadmap_years | |
| month_number | int | 1–12 within the year |

### `roadmap_tasks`
The day-level leaf node — the finest granularity in the spec (Career Goal → Year → Month → Week → Day).

| Column | Type | Notes |
|---|---|---|
| id | uuid PK | |
| roadmap_month_id | uuid FK → roadmap_months | |
| week_number | int | 1–5 within the month |
| day_number | int | 1-indexed across the whole roadmap (used for progress/nudges) |
| skill_name | text | |
| topic | text | |
| description | text | |
| duration_minutes | int | default 60 |
| difficulty | text | `easy` \| `medium` \| `hard` |
| priority | text | `low` \| `medium` \| `high` \| `critical` |
| resource_placeholder | text | filled by `course_service` in a later phase |
| project_task | text nullable | set on a block's final day |
| status | text | `pending` \| `in_progress` \| `completed` \| `skipped` |
| completed_at | timestamptz nullable | |

RLS: students can SELECT everything under their own roadmap, and UPDATE
(`status`/`completed_at`) on their own tasks directly — this is the one
place students write to a "generated" table, since marking a task done is
the whole point of tracking.

## RLS Policy Pattern (applies to every student-owned table)

```sql
alter table profiles enable row level security;

create policy "Students can view their own profile"
  on profiles for select
  using (auth.uid() = id);

create policy "Students can update their own profile"
  on profiles for update
  using (auth.uid() = id);

create policy "Students can insert their own profile"
  on profiles for insert
  with check (auth.uid() = id);
```

## Migration Location

SQL migrations live in `backend/db/migrations/`. Phase 1 migration:
`0001_init_profiles_and_roles.sql`.
