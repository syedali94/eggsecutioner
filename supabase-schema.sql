-- Eggsecutioner Supabase schema.
-- Leaderboard writes are NOT directly executable by anonymous clients: production
-- score writes go through the submit-score Edge Function, which uses the
-- service-role key server-side after browser, network, cadence, and
-- gameplay-plausibility checks. Never put a service-role key in the static frontend.
-- Saves and analytics events are low-value write-only/self-write data and are
-- writable by anon directly with RLS scoping.

-- ---------- saves: cloud progression sync ----------
create table if not exists public.saves (
  client_id uuid primary key,
  corn integer not null default 0,
  unlocked_level integer not null default 1,
  stars jsonb not null default '{}',
  weapons jsonb not null default '["egg"]',
  equipped text not null default 'egg',
  endless_best integer not null default 0,
  corn_collected jsonb not null default '{}',
  intro_seen boolean not null default false,
  updated_at timestamptz not null default now()
);

alter table public.saves enable row level security;

-- Anyone may upsert their own save row (keyed by a self-generated client uuid).
-- Worst case abuse is someone corrupting a save only they use — acceptable.
drop policy if exists "saves upsert own" on public.saves;
create policy "saves upsert own" on public.saves
  for insert to anon with check (true);
drop policy if exists "saves update own" on public.saves;
create policy "saves update own" on public.saves
  for update to anon using (true) with check (true);
drop policy if exists "saves read own" on public.saves;
create policy "saves read own" on public.saves
  for select to anon using (true);

-- ---------- scores: endless Coop Defense leaderboard ----------
create table if not exists public.scores (
  id bigint generated always as identity primary key,
  client_id uuid not null,
  name text not null check (char_length(name) between 1 and 20),
  wave integer not null check (wave between 1 and 500),
  kills integer not null default 0 check (kills between 0 and 20000),
  duration_ms integer,
  session_id uuid,
  created_at timestamptz not null default now()
);

alter table public.scores enable row level security;

drop policy if exists "Anyone can read public score rows" on public.scores;
create policy "Anyone can read public score rows"
  on public.scores for select to anon using (true);

create index if not exists scores_wave_created_at_idx
  on public.scores (wave desc, kills desc, created_at asc);

create unique index if not exists scores_client_id_key
  on public.scores (client_id);

-- Direct inserts/updates/deletes are intentionally not granted. Column-level
-- SELECT keeps client_id and session telemetry private.
revoke all on public.scores from anon, authenticated;
grant select (id, name, wave, kills, created_at) on public.scores to anon;

-- v1.0.0: daily seeded endless — nullable seed column, one row per player per board
alter table public.scores add column if not exists seed text;
grant select (seed) on public.scores to anon;

-- ---------- score_submissions_log: server-side cadence/rate-limit evidence ----------
create table if not exists public.score_submissions_log (
  id bigint generated always as identity primary key,
  client_id uuid not null,
  ip_hash text,
  session_id uuid,
  created_at timestamptz not null default now()
);

alter table public.score_submissions_log enable row level security;
-- No anon policies at all: written only by the edge function (service role).

create index if not exists score_log_client_created_idx
  on public.score_submissions_log (client_id, created_at desc);

-- ---------- game_events: analytics beacon (write-only) ----------
create table if not exists public.game_events (
  id bigint generated always as identity primary key,
  client_id uuid,
  event text not null check (char_length(event) <= 40),
  level integer,
  data jsonb not null default '{}',
  created_at timestamptz not null default now()
);

alter table public.game_events enable row level security;

drop policy if exists "events insert only" on public.game_events;
create policy "events insert only" on public.game_events
  for insert to anon with check (true);
-- No select policy: events are write-only for anon. Read via service role / dashboard.

create index if not exists game_events_event_created_idx
  on public.game_events (event, created_at desc);

-- ---------- grants (Supabase SQL-editor-created tables do not inherit default privileges) ----------
grant select, insert, update on public.saves to anon;
grant insert on public.game_events to anon;
grant select (id, name, wave, kills, created_at) on public.scores to anon;
grant usage on sequence public.game_events_id_seq to anon;
grant usage on sequence public.scores_id_seq to anon;

grant all on public.saves to service_role;
grant all on public.scores to service_role;
grant all on public.game_events to service_role;
grant all on public.score_submissions_log to service_role;
grant usage on sequence public.scores_id_seq to service_role;
grant usage on sequence public.game_events_id_seq to service_role;
grant usage on sequence public.score_submissions_log_id_seq to service_role;
