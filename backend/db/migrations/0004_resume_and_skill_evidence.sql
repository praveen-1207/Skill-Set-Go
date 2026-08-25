-- Phase 5: resume upload/parsing, skill evidence, verified student skills.

create table if not exists resumes (
  id uuid primary key default uuid_generate_v4(),
  student_id uuid not null references auth.users (id) on delete cascade,
  source_filename text,
  storage_path text,               -- private 'resumes' bucket
  file_type text not null check (file_type in ('pdf','docx')),
  status text not null default 'pending' check (status in ('pending','parsed','failed')),
  created_at timestamptz not null default now()
);

create table if not exists resume_extractions (
  id uuid primary key default uuid_generate_v4(),
  resume_id uuid not null references resumes (id) on delete cascade,
  skills jsonb not null default '[]',        -- [{ "name": ..., "claimed_level": ... }]
  projects jsonb not null default '[]',      -- [{ "name", "technologies": [...], "description" }]
  certifications jsonb not null default '[]',-- [{ "name", "provider" }]
  experience jsonb not null default '[]',    -- [{ "role", "organization", "duration", "technologies": [...] }]
  education jsonb not null default '[]',
  extracted_at timestamptz not null default now()
);

create table if not exists skills (
  id uuid primary key default uuid_generate_v4(),
  name text not null unique               -- canonical/normalized skill name
);

create table if not exists student_skills (
  id uuid primary key default uuid_generate_v4(),
  student_id uuid not null references auth.users (id) on delete cascade,
  skill_id uuid not null references skills (id) on delete cascade,
  proficiency_level text not null default 'beginner' check (proficiency_level in ('beginner','basic','intermediate','advanced')),
  confidence numeric not null default 0.3 check (confidence >= 0 and confidence <= 1),
  updated_at timestamptz not null default now(),
  unique (student_id, skill_id)
);

create table if not exists skill_evidence (
  id uuid primary key default uuid_generate_v4(),
  student_skill_id uuid not null references student_skills (id) on delete cascade,
  source_type text not null check (source_type in ('resume_project','resume_experience','certification','roadmap_task','course_completion')),
  source_id uuid,                          -- optional pointer (e.g. a roadmap_tasks.id)
  description text not null,
  strength text not null default 'weak' check (strength in ('weak','moderate','strong')),
  created_at timestamptz not null default now()
);

create table if not exists projects (
  id uuid primary key default uuid_generate_v4(),
  student_id uuid not null references auth.users (id) on delete cascade,
  resume_id uuid references resumes (id) on delete set null,
  name text not null,
  technologies jsonb not null default '[]',
  description text,
  complexity text default 'basic' check (complexity in ('basic','intermediate','advanced')),
  created_at timestamptz not null default now()
);

create table if not exists certifications (
  id uuid primary key default uuid_generate_v4(),
  student_id uuid not null references auth.users (id) on delete cascade,
  resume_id uuid references resumes (id) on delete set null,
  name text not null,
  provider text,
  related_skills jsonb not null default '[]',
  created_at timestamptz not null default now()
);

create index if not exists idx_student_skills_student on student_skills (student_id);
create index if not exists idx_skill_evidence_student_skill on skill_evidence (student_skill_id);

alter table resumes enable row level security;
alter table resume_extractions enable row level security;
alter table skills enable row level security;
alter table student_skills enable row level security;
alter table skill_evidence enable row level security;
alter table projects enable row level security;
alter table certifications enable row level security;

create policy "Students manage their own resumes"
  on resumes for all using (auth.uid() = student_id) with check (auth.uid() = student_id);

create policy "Students view extractions of their own resume"
  on resume_extractions for select
  using (exists (select 1 from resumes r where r.id = resume_id and r.student_id = auth.uid()));

create policy "Anyone can read the skills lookup table" on skills for select using (true);

create policy "Students manage their own verified skills"
  on student_skills for all using (auth.uid() = student_id) with check (auth.uid() = student_id);

create policy "Students view evidence for their own skills"
  on skill_evidence for select
  using (exists (select 1 from student_skills ss where ss.id = student_skill_id and ss.student_id = auth.uid()));

create policy "Students manage their own projects"
  on projects for all using (auth.uid() = student_id) with check (auth.uid() = student_id);

create policy "Students manage their own certifications"
  on certifications for all using (auth.uid() = student_id) with check (auth.uid() = student_id);

-- Storage bucket for resumes (private; signed access only)
insert into storage.buckets (id, name, public)
values ('resumes', 'resumes', false)
on conflict (id) do nothing;

create policy "Students upload their own resume"
  on storage.objects for insert
  with check (bucket_id = 'resumes' and (storage.foldername(name))[1] = auth.uid()::text);

create policy "Students read their own resume"
  on storage.objects for select
  using (bucket_id = 'resumes' and (storage.foldername(name))[1] = auth.uid()::text);

-- Track which roadmap milestone (completion %) should trigger a resume-upload
-- prompt. Configurable per Rule 11 ("not permanently hardcoded to exactly
-- one academic year").
alter table roadmaps add column if not exists resume_prompt_threshold_percent int not null default 25;
