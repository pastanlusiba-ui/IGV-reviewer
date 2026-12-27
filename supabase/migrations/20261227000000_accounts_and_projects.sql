-- Accounts, projects, members, invitations and per-stage notes.
-- Every permission rule is enforced here. The web app only decides what to show.

create type public.membership_role as enum ('owner', 'editor', 'reviewer', 'viewer');
create type public.review_stage as enum (
  'searching', 'screening', 'full_text_retrieval', 'full_text_screening',
  'data_extraction', 'synthesis_qa', 'report'
);

create table public.profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  email text not null,
  full_name text not null check (char_length(full_name) between 1 and 120)
);

create table public.projects (
  id uuid primary key default gen_random_uuid(),
  title text not null check (char_length(btrim(title)) between 1 and 300),
  review_question text not null default '' check (char_length(review_question) <= 4000),
  population text not null default '' check (char_length(population) <= 4000),
  intervention text not null default '' check (char_length(intervention) <= 4000),
  comparator text not null default '' check (char_length(comparator) <= 4000),
  outcome text not null default '' check (char_length(outcome) <= 4000),
  -- No cascade: an account that owns a review cannot be deleted by accident.
  created_by uuid not null references public.profiles (id),
  created_at timestamptz not null default now(),
  version integer not null default 1
);

create table public.project_members (
  project_id uuid not null references public.projects (id) on delete cascade,
  user_id uuid not null references public.profiles (id) on delete cascade,
  role public.membership_role not null,
  assigned_stages public.review_stage[] not null default '{}'
    check (array_position(assigned_stages, null) is null),
  joined_at timestamptz not null default now(),
  primary key (project_id, user_id)
);
create index project_members_user_id on public.project_members (user_id);
create unique index project_members_one_owner on public.project_members (project_id) where role = 'owner';

create table public.project_invitations (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects (id) on delete cascade,
  email text not null check (email like '%_@_%' and email !~ '\s' and char_length(email) <= 320),
  role public.membership_role not null check (role <> 'owner'),
  assigned_stages public.review_stage[] not null default '{}'
    check (array_position(assigned_stages, null) is null),
  created_at timestamptz not null default now()
);
create unique index project_invitations_one_per_email on public.project_invitations (project_id, lower(email));
create index project_invitations_email on public.project_invitations (lower(email));

create table public.stage_notes (
  project_id uuid not null references public.projects (id) on delete cascade,
  stage public.review_stage not null,
  body text not null check (char_length(body) <= 100000),
  version integer not null default 1,
  updated_by uuid references public.profiles (id) on delete set null,
  updated_at timestamptz not null default now(),
  primary key (project_id, stage)
);

-- Helpers live outside the public schema, so the API does not expose them.
create schema app_private;

create function app_private.is_member(p_project_id uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (
    select 1 from public.project_members m
    where m.project_id = p_project_id and m.user_id = (select auth.uid())
  );
$$;

create function app_private.has_role(p_project_id uuid, p_roles public.membership_role[]) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (
    select 1 from public.project_members m
    where m.project_id = p_project_id and m.user_id = (select auth.uid()) and m.role = any (p_roles)
  );
$$;

create function app_private.can_edit_stage(p_project_id uuid, p_stage public.review_stage) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (
    select 1 from public.project_members m
    where m.project_id = p_project_id
      and m.user_id = (select auth.uid())
      and (m.role = 'owner' or (m.role <> 'viewer' and p_stage = any (m.assigned_stages)))
  );
$$;

create function app_private.shares_project_with(p_user_id uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (
    select 1
    from public.project_members mine
    join public.project_members theirs using (project_id)
    where mine.user_id = (select auth.uid()) and theirs.user_id = p_user_id
  );
$$;

-- The signed-in person's email, only once they have proved it is theirs.
create function app_private.confirmed_email() returns text
language sql stable security definer set search_path = '' as $$
  select lower(u.email) from auth.users u
  where u.id = (select auth.uid()) and u.email_confirmed_at is not null;
$$;

-- Keep one profile per account.
create function app_private.sync_profile() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.profiles (id, email, full_name)
  values (
    new.id,
    coalesce(new.email, ''),
    coalesce(
      nullif(left(btrim(new.raw_user_meta_data ->> 'full_name'), 120), ''),
      nullif(left(split_part(new.email, '@', 1), 120), ''),
      'Unnamed'
    )
  )
  on conflict (id) do update set email = excluded.email;
  return new;
end;
$$;
create trigger sync_profile after insert or update of email on auth.users
  for each row execute function app_private.sync_profile();

-- Accounts made before this migration.
insert into public.profiles (id, email, full_name)
select id, coalesce(email, ''), coalesce(nullif(left(split_part(email, '@', 1), 120), ''), 'Unnamed')
from auth.users;

-- Functions the web app calls.

create function public.create_project(p_title text, p_review_question text default '') returns uuid
language plpgsql security definer set search_path = '' as $$
declare
  v_id uuid;
begin
  if auth.uid() is null then
    raise exception 'Sign in first.' using errcode = '42501';
  end if;
  insert into public.projects (title, review_question, created_by)
  values (btrim(p_title), btrim(p_review_question), auth.uid())
  returning id into v_id;
  insert into public.project_members (project_id, user_id, role) values (v_id, auth.uid(), 'owner');
  return v_id;
end;
$$;

-- Saves only if nobody else saved since p_version was loaded. HTTP 409 otherwise.
create function public.save_project_details(
  p_project_id uuid, p_version integer, p_title text, p_review_question text,
  p_population text, p_intervention text, p_comparator text, p_outcome text
) returns integer
language plpgsql security definer set search_path = '' as $$
declare
  v_version integer;
begin
  if not app_private.has_role(p_project_id, '{owner,editor}') then
    raise exception 'Only the owner and editors can change project details.' using errcode = '42501';
  end if;
  update public.projects set
    title = btrim(p_title), review_question = btrim(p_review_question),
    population = btrim(p_population), intervention = btrim(p_intervention),
    comparator = btrim(p_comparator), outcome = btrim(p_outcome),
    version = version + 1
  where id = p_project_id and version = p_version
  returning version into v_version;
  if v_version is null then
    raise exception 'Someone else saved a newer version.' using errcode = 'PT409';
  end if;
  return v_version;
end;
$$;

-- p_version is 0 when the stage had no note yet. HTTP 409 if someone saved first.
create function public.save_stage_note(
  p_project_id uuid, p_stage public.review_stage, p_version integer, p_body text
) returns integer
language plpgsql security definer set search_path = '' as $$
declare
  v_version integer;
begin
  if not app_private.can_edit_stage(p_project_id, p_stage) then
    raise exception 'This stage is not assigned to you.' using errcode = '42501';
  end if;
  if p_version = 0 then
    insert into public.stage_notes (project_id, stage, body, updated_by)
    values (p_project_id, p_stage, p_body, auth.uid())
    on conflict (project_id, stage) do nothing
    returning version into v_version;
  else
    update public.stage_notes
    set body = p_body, version = version + 1, updated_by = auth.uid(), updated_at = now()
    where project_id = p_project_id and stage = p_stage and version = p_version
    returning version into v_version;
  end if;
  if v_version is null then
    raise exception 'Someone else saved a newer version.' using errcode = 'PT409';
  end if;
  return v_version;
end;
$$;

create function public.my_invitations()
returns table (id uuid, project_title text, invited_by text, role public.membership_role, assigned_stages public.review_stage[])
language sql stable security definer set search_path = '' as $$
  select i.id, p.title, o.full_name, i.role, i.assigned_stages
  from public.project_invitations i
  join public.projects p on p.id = i.project_id
  join public.project_members m on m.project_id = p.id and m.role = 'owner'
  join public.profiles o on o.id = m.user_id
  where lower(i.email) = app_private.confirmed_email()
  order by i.created_at;
$$;

-- Accepting or declining uses the invitation up. Returns the project when accepted.
create function public.answer_invitation(p_invitation_id uuid, p_accept boolean) returns uuid
language plpgsql security definer set search_path = '' as $$
declare
  v_invitation public.project_invitations;
begin
  delete from public.project_invitations
  where id = p_invitation_id and lower(email) = app_private.confirmed_email()
  returning * into v_invitation;
  if v_invitation.id is null then
    raise exception 'This invitation is no longer available.' using errcode = 'P0002';
  end if;
  if not p_accept then
    return null;
  end if;
  insert into public.project_members (project_id, user_id, role, assigned_stages)
  values (v_invitation.project_id, auth.uid(), v_invitation.role, v_invitation.assigned_stages)
  on conflict do nothing;
  return v_invitation.project_id;
end;
$$;

-- Access. Start from nothing, then allow only what the app needs.

alter table public.profiles enable row level security;
alter table public.projects enable row level security;
alter table public.project_members enable row level security;
alter table public.project_invitations enable row level security;
alter table public.stage_notes enable row level security;

revoke all on public.profiles, public.projects, public.project_members,
  public.project_invitations, public.stage_notes from anon, authenticated;

grant select on public.profiles, public.projects, public.project_members,
  public.project_invitations, public.stage_notes to authenticated;
grant update (role, assigned_stages) on public.project_members to authenticated;
grant delete on public.project_members, public.project_invitations to authenticated;
grant insert (project_id, email, role, assigned_stages) on public.project_invitations to authenticated;

create policy "See yourself and people you share a project with" on public.profiles
  for select to authenticated using (id = (select auth.uid()) or app_private.shares_project_with(id));

create policy "Members see the project" on public.projects
  for select to authenticated using (app_private.is_member(id));

create policy "Members see the team" on public.project_members
  for select to authenticated using (app_private.is_member(project_id));
create policy "The owner changes roles and stages" on public.project_members
  for update to authenticated
  using (role <> 'owner' and app_private.has_role(project_id, '{owner}'))
  with check (role <> 'owner');
create policy "The owner removes people, and people can leave" on public.project_members
  for delete to authenticated
  using (role <> 'owner' and (user_id = (select auth.uid()) or app_private.has_role(project_id, '{owner}')));

create policy "The owner sees invitations" on public.project_invitations
  for select to authenticated using (app_private.has_role(project_id, '{owner}'));
create policy "The owner invites people" on public.project_invitations
  for insert to authenticated with check (app_private.has_role(project_id, '{owner}'));
create policy "The owner withdraws invitations" on public.project_invitations
  for delete to authenticated using (app_private.has_role(project_id, '{owner}'));

create policy "Members read stage notes" on public.stage_notes
  for select to authenticated using (app_private.is_member(project_id));

revoke execute on all functions in schema app_private from public;
grant usage on schema app_private to authenticated;
grant execute on function
  app_private.is_member, app_private.has_role, app_private.shares_project_with
  to authenticated;

revoke execute on function public.create_project, public.save_project_details, public.save_stage_note,
  public.my_invitations, public.answer_invitation from public, anon;
grant execute on function public.create_project, public.save_project_details, public.save_stage_note,
  public.my_invitations, public.answer_invitation to authenticated;
