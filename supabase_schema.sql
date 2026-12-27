-- CampusPing Step 5: Supabase Postgres Schema + Row Level Security (RLS)
-- Run this once in your Supabase Dashboard -> SQL Editor.

-- 1. Students table (linked 1-to-1 with Supabase Auth users)
create table if not exists public.students (
    id uuid primary key references auth.users(id) on delete cascade,
    college_id text not null default 'default',
    name text not null,
    year int not null check (year between 1 and 4),
    branch text not null,
    division text not null default '',
    groups text[] not null default '{}',
    telegram_chat_id text,
    telegram_link_code text,
    consent_given boolean not null default false,
    created_at timestamptz not null default now()
);

-- 2. Staff table (only approved staff can publish notices)
create table if not exists public.staff (
    id uuid primary key references auth.users(id) on delete cascade,
    college_id text not null default 'default',
    role text not null default 'faculty',
    approved boolean not null default false,
    created_at timestamptz not null default now()
);

-- 3. Notices table
create table if not exists public.notices (
    id uuid primary key default gen_random_uuid(),
    college_id text not null default 'default',
    title text not null,
    category text not null,
    action text not null default '',
    dates jsonb not null default '[]'::jsonb,
    audience jsonb not null default '{"years": [], "branches": [], "divisions": [], "groups": []}'::jsonb,
    uncertain_audience boolean not null default false,
    evidence text not null default '',
    file_url text,
    status text not null default 'published' check (status in ('draft', 'published')),
    posted_by uuid references auth.users(id) on delete set null,
    created_at timestamptz not null default now()
);

-- 4. Student-Notice tracking table (seen, done, reminders_sent)
create table if not exists public.student_notice (
    student_id uuid not null references public.students(id) on delete cascade,
    notice_id uuid not null references public.notices(id) on delete cascade,
    seen boolean not null default false,
    done boolean not null default false,
    reminders_sent jsonb not null default '[]'::jsonb,
    updated_at timestamptz not null default now(),
    primary key (student_id, notice_id)
);

-- =========================================================
-- Enable Row Level Security (RLS) on all tables
-- =========================================================
alter table public.students enable row level security;
alter table public.staff enable row level security;
alter table public.notices enable row level security;
alter table public.student_notice enable row level security;

-- Students: users can only read/write/delete their own profile
create policy "students_select_own" on public.students
    for select using (auth.uid() = id);
create policy "students_insert_own" on public.students
    for insert with check (auth.uid() = id);
create policy "students_update_own" on public.students
    for update using (auth.uid() = id);
create policy "students_delete_own" on public.students
    for delete using (auth.uid() = id);

-- Staff: users can read their own staff row
create policy "staff_select_own" on public.staff
    for select using (auth.uid() = id);

-- Notices: any logged-in user can read published notices
create policy "notices_select_published" on public.notices
    for select using (auth.role() = 'authenticated' and status = 'published');

-- Notices: only approved staff can read drafts, insert, or update notices
create policy "notices_staff_all" on public.notices
    for all using (
        exists (
            select 1 from public.staff s
            where s.id = auth.uid() and s.approved = true
        )
    )
    with check (
        exists (
            select 1 from public.staff s
            where s.id = auth.uid() and s.approved = true
        )
    );

-- Student-Notice: students can only read/write their own status rows
create policy "student_notice_own" on public.student_notice
    for all using (auth.uid() = student_id)
    with check (auth.uid() = student_id);

-- =========================================================
-- Role privileges for Supabase API roles (RLS still applies to authenticated)
-- =========================================================
grant usage on schema public to anon, authenticated, service_role;
grant all on all tables in schema public to service_role;
grant select, insert, update, delete on public.students, public.student_notice to authenticated;
grant select, insert, update on public.notices to authenticated;
grant select on public.staff to authenticated;
