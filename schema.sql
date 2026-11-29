-- ICON PUCLIC SCHOOL - Supabase setup
-- 1) Create a Supabase project.
-- 2) Run this entire script in SQL Editor.
-- 3) Create your admin in Authentication > Users (email/password).
-- 4) Copy that user's UUID and run the INSERT below.
create extension if not exists pgcrypto;

create table if not exists public.admin_profiles (
 id uuid primary key references auth.users(id) on delete cascade,
 full_name text not null default 'School Admin',
 is_active boolean not null default true,
 created_at timestamptz not null default now()
);

create table if not exists public.students (
 id uuid primary key default gen_random_uuid(),
 admission_no text not null unique,
 full_name text not null,
 class_name text not null,
 section text,
 branch text not null check (branch = 'Branch 1'),
 guardian_phone text,
 dob date,
 address text,
 created_at timestamptz not null default now()
);

create table if not exists public.payments (
 id uuid primary key default gen_random_uuid(),
 receipt_no bigint generated always as identity unique,
 student_id uuid not null references public.students(id),
 branch text not null check (branch = 'Branch 1'),
 fee_items jsonb not null default '[]'::jsonb,
 total_amount numeric(12,2) not null check (total_amount > 0),
 payment_mode text not null default 'Cash',
 note text,
 created_by uuid references auth.users(id),
 paid_at timestamptz not null default now()
);

alter table public.admin_profiles enable row level security;
alter table public.students enable row level security;
alter table public.payments enable row level security;

create or replace function public.is_school_admin()
returns boolean language sql stable security definer set search_path=public
as $$ select exists(select 1 from public.admin_profiles p where p.id=auth.uid() and p.is_active=true); $$;

drop policy if exists "admin can read own profile" on public.admin_profiles;
create policy "admin can read own profile" on public.admin_profiles for select to authenticated using (id=auth.uid() and is_active=true);

drop policy if exists "admin manages students" on public.students;
create policy "admin manages students" on public.students for all to authenticated using (public.is_school_admin()) with check (public.is_school_admin());

drop policy if exists "admin manages payments" on public.payments;
create policy "admin manages payments" on public.payments for all to authenticated using (public.is_school_admin()) with check (public.is_school_admin());

-- After creating the admin in Authentication > Users, replace UUID below:
-- insert into public.admin_profiles(id, full_name) values ('YOUR-AUTH-USER-UUID','School Admin');
