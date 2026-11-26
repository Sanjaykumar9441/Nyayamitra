alter table public.tasks
  add column if not exists notes text,
  add column if not exists reference_number text;

create table if not exists public.matter_notes (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users(id) on delete cascade,
  matter_id uuid not null references public.matters(id) on delete cascade,
  content text not null check (char_length(content) between 1 and 5000),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists matter_notes_matter_created_idx
  on public.matter_notes (matter_id, created_at desc);

alter table public.matter_notes enable row level security;

create policy "Users read own matter notes" on public.matter_notes
  for select to authenticated using (
    user_id = (select auth.uid())
    and exists (
      select 1 from public.matters m
      where m.id = matter_id and m.user_id = (select auth.uid())
    )
  );

create policy "Users create own matter notes" on public.matter_notes
  for insert to authenticated with check (
    user_id = (select auth.uid())
    and exists (
      select 1 from public.matters m
      where m.id = matter_id and m.user_id = (select auth.uid())
    )
  );

create policy "Users delete own matter notes" on public.matter_notes
  for delete to authenticated using (
    user_id = (select auth.uid())
    and exists (
      select 1 from public.matters m
      where m.id = matter_id and m.user_id = (select auth.uid())
    )
  );
