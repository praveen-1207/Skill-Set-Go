-- Phase 1: profiles + target_roles, with RLS.

create extension if not exists "uuid-ossp";

create table if not exists profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  full_name text,
  college_name text,
  department text,
  current_year text check (current_year in ('1st','2nd','3rd','4th')),
  graduation_year int,
  target_role text,
  roadmap_horizon_yrs int,
  onboarding_complete boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

alter table profiles enable row level security;

create policy "Students can view their own profile"
  on profiles for select
  using (auth.uid() = id);

create policy "Students can insert their own profile"
  on profiles for insert
  with check (auth.uid() = id);

create policy "Students can update their own profile"
  on profiles for update
  using (auth.uid() = id);

-- Auto-create a blank profile row whenever a new auth user signs up.
create or replace function public.handle_new_user()
returns trigger as $$
begin
  insert into public.profiles (id) values (new.id);
  return new;
end;
$$ language plpgsql security definer;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute procedure public.handle_new_user();

-- target_roles: publicly readable seed + custom student-submitted roles
create table if not exists target_roles (
  id uuid primary key default uuid_generate_v4(),
  name text not null unique,
  category text,
  is_custom boolean not null default false,
  created_by uuid references auth.users (id),
  created_at timestamptz not null default now()
);

alter table target_roles enable row level security;

create policy "Anyone can read target roles"
  on target_roles for select
  using (true);

create policy "Authenticated users can add custom roles"
  on target_roles for insert
  with check (auth.uid() is not null);

-- updated_at trigger helper, reused by later-phase tables too
create or replace function public.set_updated_at()
returns trigger as $$
begin
  new.updated_at = now();
  return new;
end;
$$ language plpgsql;

create trigger set_profiles_updated_at
  before update on profiles
  for each row execute procedure public.set_updated_at();
