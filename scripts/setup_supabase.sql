-- Run this in the Supabase SQL Editor to create the required tables.

create table if not exists meals (
    id uuid default gen_random_uuid() primary key,
    user_phone text not null,
    meal_type text not null,
    raw_text text not null,
    parsed_items jsonb default '[]'::jsonb,
    estimated_calories int not null default 0,
    calorie_range_low int,
    calorie_range_high int,
    confidence text default 'medium',
    logged_at timestamptz not null default now(),
    date date not null default current_date
);

create table if not exists step_logs (
    id uuid default gen_random_uuid() primary key,
    user_phone text not null,
    steps int not null,
    verified boolean not null default false,
    source text not null default 'text',
    screenshot_url text,
    logged_at timestamptz not null default now(),
    date date not null default current_date
);

create table if not exists checkins (
    id uuid default gen_random_uuid() primary key,
    user_phone text not null,
    checkin_type text not null,
    status text not null default 'sent',
    sent_at timestamptz not null default now(),
    responded_at timestamptz,
    reminder_count int not null default 0,
    date date not null default current_date
);

create table if not exists daily_summaries (
    id uuid default gen_random_uuid() primary key,
    user_phone text not null,
    date date not null,
    total_calories int not null default 0,
    verified_steps int not null default 0,
    missed_checkins int not null default 0,
    summary_text text,
    email_sent boolean not null default false,
    created_at timestamptz not null default now()
);

-- Indexes for common queries
create index if not exists idx_meals_user_date on meals(user_phone, date);
create index if not exists idx_step_logs_user_date on step_logs(user_phone, date);
create index if not exists idx_checkins_user_date on checkins(user_phone, date);
create index if not exists idx_daily_summaries_user_date on daily_summaries(user_phone, date);
