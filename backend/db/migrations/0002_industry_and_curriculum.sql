-- Phase 2: job/industry data, curriculum data, and their comparison outputs.

-- ===== Industry side =====

create table if not exists job_roles (
  id uuid primary key default uuid_generate_v4(),
  name text not null unique,          -- normalized role name, e.g. "Backend Developer"
  created_at timestamptz not null default now()
);

create table if not exists job_descriptions (
  id uuid primary key default uuid_generate_v4(),
  job_role_id uuid not null references job_roles (id) on delete cascade,
  source text not null,                -- adapter name, e.g. "generic_html", "public_api"
  source_url text,
  raw_text text not null,
  fetched_at timestamptz not null default now()
);

create index if not exists idx_job_descriptions_role on job_descriptions (job_role_id);

-- Cached, role-level industry skill profile (Rule 33: don't recompute per student)
create table if not exists industry_skills (
  id uuid primary key default uuid_generate_v4(),
  job_role_id uuid not null references job_roles (id) on delete cascade,
  skill_name text not null,            -- normalized, e.g. "PostgreSQL"
  importance numeric not null check (importance >= 0 and importance <= 1),
  source_count int not null default 1, -- how many job descriptions mentioned it
  updated_at timestamptz not null default now(),
  unique (job_role_id, skill_name)
);

alter table job_roles enable row level security;
alter table job_descriptions enable row level security;
alter table industry_skills enable row level security;

create policy "Anyone can read job roles" on job_roles for select using (true);
create policy "Anyone can read industry skills" on industry_skills for select using (true);
create policy "Anyone can read job descriptions" on job_descriptions for select using (true);
-- Writes to these three tables are performed by the backend using the
-- service-role key only (scraping/caching pipeline), never directly by students.

-- ===== Curriculum side (student-owned) =====

create table if not exists curriculums (
  id uuid primary key default uuid_generate_v4(),
  student_id uuid not null references auth.users (id) on delete cascade,
  source_filename text,
  storage_path text,                   -- Supabase Storage path to the uploaded syllabus PDF
  status text not null default 'pending' check (status in ('pending','parsed','failed')),
  created_at timestamptz not null default now()
);

create table if not exists curriculum_subjects (
  id uuid primary key default uuid_generate_v4(),
  curriculum_id uuid not null references curriculums (id) on delete cascade,
  subject_name text not null,
  raw_excerpt text                     -- snippet of syllabus text this subject was extracted from
);

create table if not exists curriculum_skills (
  id uuid primary key default uuid_generate_v4(),
  curriculum_subject_id uuid not null references curriculum_subjects (id) on delete cascade,
  skill_name text not null,            -- normalized skill, e.g. "SQL"
  coverage_level text not null default 'low' check (coverage_level in ('low','medium','high'))
);

alter table curriculums enable row level security;
alter table curriculum_subjects enable row level security;
alter table curriculum_skills enable row level security;

create policy "Students manage their own curriculums"
  on curriculums for all
  using (auth.uid() = student_id)
  with check (auth.uid() = student_id);

create policy "Students view subjects of their own curriculum"
  on curriculum_subjects for select
  using (exists (select 1 from curriculums c where c.id = curriculum_id and c.student_id = auth.uid()));

create policy "Students view skills of their own curriculum"
  on curriculum_skills for select
  using (
    exists (
      select 1 from curriculum_subjects cs
      join curriculums c on c.id = cs.curriculum_id
      where cs.id = curriculum_subject_id and c.student_id = auth.uid()
    )
  );

-- Backend (service role) performs inserts for subjects/skills after parsing.

-- ===== Comparison output (student-owned) =====

create table if not exists curriculum_gaps (
  id uuid primary key default uuid_generate_v4(),
  student_id uuid not null references auth.users (id) on delete cascade,
  curriculum_id uuid not null references curriculums (id) on delete cascade,
  job_role_id uuid not null references job_roles (id),
  alignment_percent numeric not null check (alignment_percent >= 0 and alignment_percent <= 100),
  covered_skills jsonb not null default '[]',
  partially_covered_skills jsonb not null default '[]',
  missing_skills jsonb not null default '[]',
  computed_at timestamptz not null default now()
);

alter table curriculum_gaps enable row level security;

create policy "Students view their own curriculum gaps"
  on curriculum_gaps for select
  using (auth.uid() = student_id);

-- Storage bucket for syllabus uploads (private; access via signed URLs only)
insert into storage.buckets (id, name, public)
values ('syllabi', 'syllabi', false)
on conflict (id) do nothing;

create policy "Students upload their own syllabus"
  on storage.objects for insert
  with check (bucket_id = 'syllabi' and (storage.foldername(name))[1] = auth.uid()::text);

create policy "Students read their own syllabus"
  on storage.objects for select
  using (bucket_id = 'syllabi' and (storage.foldername(name))[1] = auth.uid()::text);
