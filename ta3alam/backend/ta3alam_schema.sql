-- TA3ALAM backend: isolated, ta3alam_/ta3_ prefixed only. Does not touch Supabase Auth or any other table.
create extension if not exists pgcrypto with schema extensions;

create table if not exists public.ta3alam_users(
  id uuid primary key default gen_random_uuid(),
  username text not null unique check (username ~ '^[a-z0-9_.+@-]{3,64}$'),
  display_name text not null default '',
  pass_hash text not null,
  created_at timestamptz not null default now());
create table if not exists public.ta3alam_sessions(
  token_hash text primary key,
  user_id uuid not null references public.ta3alam_users(id) on delete cascade,
  created_at timestamptz not null default now(),
  expires_at timestamptz not null default now() + interval '90 days');
create table if not exists public.ta3alam_state(
  user_id uuid primary key references public.ta3alam_users(id) on delete cascade,
  data jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now());
create table if not exists public.ta3alam_attempts(
  username text, at timestamptz not null default now());
create index if not exists ta3alam_attempts_idx on public.ta3alam_attempts(username, at);

alter table public.ta3alam_users enable row level security;
alter table public.ta3alam_sessions enable row level security;
alter table public.ta3alam_state enable row level security;
alter table public.ta3alam_attempts enable row level security;
-- no policies: anon/authenticated cannot read tables directly, only via the functions below.

create or replace function public.ta3_session_user(p_token text) returns uuid
language sql security definer set search_path=public,extensions as $$
  select user_id from ta3alam_sessions
  where token_hash = encode(digest(p_token,'sha256'),'hex') and expires_at > now() $$;

create or replace function public.ta3_register(p_username text, p_password text, p_display text default '')
returns jsonb language plpgsql security definer set search_path=public,extensions as $$
declare u text := lower(trim(p_username)); uid uuid; tok text;
begin
  if u !~ '^[a-z0-9_.+@-]{3,64}$' then return jsonb_build_object('error','bad_username'); end if;
  if length(coalesce(p_password,'')) < 6 then return jsonb_build_object('error','weak_password'); end if;
  if exists(select 1 from ta3alam_users where username=u) then return jsonb_build_object('error','username_taken'); end if;
  insert into ta3alam_users(username,display_name,pass_hash)
    values(u, left(coalesce(p_display,''),60), crypt(p_password, gen_salt('bf',8))) returning id into uid;
  tok := encode(gen_random_bytes(32),'hex');
  insert into ta3alam_sessions(token_hash,user_id) values(encode(digest(tok,'sha256'),'hex'),uid);
  return jsonb_build_object('token',tok,'username',u,'display_name',left(coalesce(p_display,''),60));
end $$;

create or replace function public.ta3_login(p_username text, p_password text)
returns jsonb language plpgsql security definer set search_path=public,extensions as $$
declare u text := lower(trim(p_username)); r ta3alam_users; tok text;
begin
  if (select count(*) from ta3alam_attempts where username=u and at > now()-interval '10 minutes') >= 8 then
    return jsonb_build_object('error','too_many_attempts'); end if;
  select * into r from ta3alam_users where username=u;
  if r.id is null or r.pass_hash <> crypt(p_password, r.pass_hash) then
    insert into ta3alam_attempts(username) values(u);
    return jsonb_build_object('error','bad_credentials'); end if;
  delete from ta3alam_attempts where username=u;
  tok := encode(gen_random_bytes(32),'hex');
  insert into ta3alam_sessions(token_hash,user_id) values(encode(digest(tok,'sha256'),'hex'),r.id);
  return jsonb_build_object('token',tok,'username',r.username,'display_name',r.display_name);
end $$;

create or replace function public.ta3_logout(p_token text) returns void
language sql security definer set search_path=public,extensions as $$
  delete from ta3alam_sessions where token_hash = encode(digest(p_token,'sha256'),'hex') $$;

create or replace function public.ta3_pull(p_token text) returns jsonb
language plpgsql security definer set search_path=public,extensions as $$
declare uid uuid := ta3_session_user(p_token); s ta3alam_state;
begin
  if uid is null then return jsonb_build_object('error','bad_session'); end if;
  select * into s from ta3alam_state where user_id=uid;
  return jsonb_build_object('data',coalesce(s.data,'{}'::jsonb),'updated_at',s.updated_at);
end $$;

create or replace function public.ta3_push(p_token text, p_data jsonb) returns jsonb
language plpgsql security definer set search_path=public,extensions as $$
declare uid uuid := ta3_session_user(p_token);
begin
  if uid is null then return jsonb_build_object('error','bad_session'); end if;
  if pg_column_size(p_data) > 500000 then return jsonb_build_object('error','too_large'); end if;
  insert into ta3alam_state(user_id,data,updated_at) values(uid,p_data,now())
    on conflict(user_id) do update set data=excluded.data, updated_at=now();
  return jsonb_build_object('ok',true);
end $$;

create or replace function public.ta3_leaderboard() returns jsonb
language sql security definer set search_path=public,extensions as $$
  select coalesce(jsonb_agg(x),'[]'::jsonb) from (
    select u.username, u.display_name,
      coalesce(jsonb_array_length(s.data->'completed'),0) as completed
    from ta3alam_users u left join ta3alam_state s on s.user_id=u.id
    order by completed desc, u.created_at limit 20) x $$;

revoke all on function public.ta3_session_user(text) from public, anon, authenticated;
grant execute on function public.ta3_register(text,text,text), public.ta3_login(text,text),
  public.ta3_logout(text), public.ta3_pull(text), public.ta3_push(text,jsonb), public.ta3_leaderboard()
  to anon, authenticated;
