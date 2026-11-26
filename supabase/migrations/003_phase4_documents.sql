alter table public.generated_drafts
  add column if not exists fields jsonb not null default '{}'::jsonb,
  add column if not exists template_version text not null default '1.0.0',
  add column if not exists jurisdiction text not null default 'India; confirm applicable jurisdiction.',
  add column if not exists completeness_report jsonb not null default '{}'::jsonb;

create table public.draft_revisions (
  id uuid primary key default gen_random_uuid(),
  draft_id uuid not null references public.generated_drafts(id) on delete cascade,
  user_id uuid not null references public.users(id) on delete cascade,
  content_version integer not null check (content_version > 0),
  fields jsonb not null default '{}'::jsonb,
  content text not null,
  completeness_report jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  unique (draft_id, content_version)
);

create index draft_revisions_draft_version_idx
  on public.draft_revisions (draft_id, content_version desc);

alter table public.draft_revisions enable row level security;

create policy "Users read own draft revisions" on public.draft_revisions
  for select to authenticated using (
    user_id = (select auth.uid())
    and exists (
      select 1 from public.generated_drafts d
      where d.id = draft_id and d.user_id = (select auth.uid())
    )
  );

create policy "Users create own draft revisions" on public.draft_revisions
  for insert to authenticated with check (
    user_id = (select auth.uid())
    and exists (
      select 1 from public.generated_drafts d
      where d.id = draft_id and d.user_id = (select auth.uid())
    )
  );
