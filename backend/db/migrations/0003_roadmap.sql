-- Phase 3: personalized multi-year roadmap + progress tracking.

create table if not exists roadmaps (
  id uuid primary key default uuid_generate_v4(),
  student_id uuid not null references auth.users (id) on delete cascade,
  target_role text not null,
  horizon_years int not null,
  start_date date not null default current_date,
  source_curriculum_id uuid references curriculums (id),  -- nullable: roadmap can predate a syllabus upload
  status text not null default 'active' check (status in ('active','superseded')),
  created_at timestamptz not null default now()
);

create table if not exists roadmap_years (
  id uuid primary key default uuid_generate_v4(),
  roadmap_id uuid not null references roadmaps (id) on delete cascade,
  year_number int not null,          -- 1-indexed relative to roadmap start
  theme text,                         -- short label, e.g. "Foundations"
  unique (roadmap_id, year_number)
);

create table if not exists roadmap_months (
  id uuid primary key default uuid_generate_v4(),
  roadmap_year_id uuid not null references roadmap_years (id) on delete cascade,
  month_number int not null,          -- 1-indexed within the year (1-12)
  unique (roadmap_year_id, month_number)
);

create table if not exists roadmap_tasks (
  id uuid primary key default uuid_generate_v4(),
  roadmap_month_id uuid not null references roadmap_months (id) on delete cascade,
  week_number int not null,           -- 1-indexed within the month (1-5)
  day_number int not null,            -- 1-indexed within the roadmap overall (for ordering/nudges)
  skill_name text not null,
  topic text not null,
  description text,
  duration_minutes int not null default 60,
  difficulty text not null default 'medium' check (difficulty in ('easy','medium','hard')),
  priority text not null default 'medium' check (priority in ('low','medium','high','critical')),
  resource_placeholder text,           -- filled by course_service in a later phase
  project_task text,
  status text not null default 'pending' check (status in ('pending','in_progress','completed','skipped')),
  completed_at timestamptz
);

create index if not exists idx_roadmap_tasks_month on roadmap_tasks (roadmap_month_id);
create index if not exists idx_roadmap_tasks_day on roadmap_tasks (day_number);

alter table roadmaps enable row level security;
alter table roadmap_years enable row level security;
alter table roadmap_months enable row level security;
alter table roadmap_tasks enable row level security;

create policy "Students manage their own roadmaps"
  on roadmaps for all
  using (auth.uid() = student_id)
  with check (auth.uid() = student_id);

create policy "Students view years of their own roadmap"
  on roadmap_years for select
  using (exists (select 1 from roadmaps r where r.id = roadmap_id and r.student_id = auth.uid()));

create policy "Students view months of their own roadmap"
  on roadmap_months for select
  using (
    exists (
      select 1 from roadmap_years ry
      join roadmaps r on r.id = ry.roadmap_id
      where ry.id = roadmap_year_id and r.student_id = auth.uid()
    )
  );

create policy "Students view tasks of their own roadmap"
  on roadmap_tasks for select
  using (
    exists (
      select 1 from roadmap_months rm
      join roadmap_years ry on ry.id = rm.roadmap_year_id
      join roadmaps r on r.id = ry.roadmap_id
      where rm.id = roadmap_month_id and r.student_id = auth.uid()
    )
  );

-- Students CAN update their own task status (mark complete/in-progress/skipped)
create policy "Students update status of their own tasks"
  on roadmap_tasks for update
  using (
    exists (
      select 1 from roadmap_months rm
      join roadmap_years ry on ry.id = rm.roadmap_year_id
      join roadmaps r on r.id = ry.roadmap_id
      where rm.id = roadmap_month_id and r.student_id = auth.uid()
    )
  );

-- years/months/tasks are inserted by the backend (service role) during generation.
