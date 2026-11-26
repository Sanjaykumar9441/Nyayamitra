create schema if not exists extensions;
create extension if not exists pgcrypto;
create extension if not exists vector with schema extensions;

create table public.users (
  id uuid primary key references auth.users(id) on delete cascade,
  preferred_language text not null default 'en' check (preferred_language in ('en', 'te')),
  accessibility_preferences jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create or replace function public.handle_new_auth_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.users (id) values (new.id)
  on conflict (id) do nothing;
  return new;
end;
$$;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute procedure public.handle_new_auth_user();

create table public.matters (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users(id) on delete cascade,
  title text not null check (length(title) between 1 and 160),
  category text not null check (length(category) between 1 and 80),
  jurisdiction_state text,
  jurisdiction_district text,
  status text not null default 'open',
  issue_summary text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.conversations (
  id uuid primary key default gen_random_uuid(),
  matter_id uuid references public.matters(id) on delete cascade,
  user_id uuid not null references public.users(id) on delete cascade,
  language text not null default 'en' check (language in ('en', 'te')),
  created_at timestamptz not null default now()
);

create table public.messages (
  id uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references public.conversations(id) on delete cascade,
  role text not null check (role in ('user', 'assistant', 'system')),
  content text not null,
  source_metadata jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now()
);

create table public.documents (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users(id) on delete cascade,
  matter_id uuid references public.matters(id) on delete cascade,
  storage_path text not null unique
    check (storage_path like (user_id::text || '/' || id::text || '/%')),
  filename text not null,
  mime_type text not null,
  checksum text not null,
  status text not null default 'uploaded',
  uploaded_at timestamptz not null default now()
);

create table public.document_extractions (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references public.documents(id) on delete cascade,
  page_number integer not null check (page_number > 0),
  extracted_text text not null,
  confidence numeric check (confidence between 0 and 1),
  extraction_version text not null
);

create table public.evidence_items (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users(id) on delete cascade,
  matter_id uuid not null references public.matters(id) on delete cascade,
  document_id uuid references public.documents(id) on delete set null,
  event_date date,
  description text not null,
  verification_status text not null default 'user_provided_unverified',
  created_at timestamptz not null default now()
);

create table public.timeline_events (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users(id) on delete cascade,
  matter_id uuid not null references public.matters(id) on delete cascade,
  event_date date,
  title text not null,
  description text not null,
  source_document_id uuid references public.documents(id) on delete set null,
  created_at timestamptz not null default now()
);

create table public.generated_drafts (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users(id) on delete cascade,
  matter_id uuid references public.matters(id) on delete cascade,
  template_type text not null,
  language text not null default 'en' check (language in ('en', 'te')),
  content text,
  content_version integer not null default 1,
  review_status text not null default 'draft_review_required',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.tasks (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users(id) on delete cascade,
  matter_id uuid not null references public.matters(id) on delete cascade,
  title text not null,
  due_date date,
  due_date_source text,
  status text not null default 'not_started',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.reminders (
  id uuid primary key default gen_random_uuid(),
  task_id uuid not null references public.tasks(id) on delete cascade,
  user_id uuid not null references public.users(id) on delete cascade,
  notification_channel text not null,
  scheduled_at timestamptz not null,
  created_at timestamptz not null default now()
);

create table public.legal_sources (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  authority text not null,
  url text not null,
  jurisdiction text,
  document_type text,
  publication_date date,
  effective_date date,
  last_verified_at timestamptz,
  version text,
  status text not null default 'unverified'
);

create table public.legal_chunks (
  id uuid primary key default gen_random_uuid(),
  source_id uuid not null references public.legal_sources(id) on delete cascade,
  text text not null,
  page_or_section text,
  embedding extensions.vector,
  version text not null
);

create table public.directory_entries (
  id uuid primary key default gen_random_uuid(),
  institution_type text not null,
  name text not null,
  jurisdiction_state text,
  jurisdiction_district text,
  address text,
  phone text,
  official_url text,
  verified_at timestamptz,
  source_url text
);

create table public.consents (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users(id) on delete cascade,
  purpose text not null,
  scope text not null,
  granted_at timestamptz not null default now(),
  revoked_at timestamptz
);

create table public.audit_events (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references public.users(id) on delete set null,
  action text not null,
  resource_type text not null,
  resource_id uuid,
  timestamp timestamptz not null default now()
);

create index matters_user_updated_idx on public.matters (user_id, updated_at desc);
create index conversations_user_created_idx on public.conversations (user_id, created_at desc);
create index messages_conversation_created_idx on public.messages (conversation_id, created_at);
create index documents_user_uploaded_idx on public.documents (user_id, uploaded_at desc);
create index evidence_matter_date_idx on public.evidence_items (matter_id, event_date);
create index timeline_matter_date_idx on public.timeline_events (matter_id, event_date);
create index drafts_user_updated_idx on public.generated_drafts (user_id, updated_at desc);
create index tasks_user_status_idx on public.tasks (user_id, status);
create index reminders_user_scheduled_idx on public.reminders (user_id, scheduled_at);
create index legal_chunks_source_idx on public.legal_chunks (source_id);
create index directory_state_district_idx
  on public.directory_entries (jurisdiction_state, jurisdiction_district);
create index audit_user_timestamp_idx on public.audit_events (user_id, timestamp desc);

alter table public.users enable row level security;
alter table public.matters enable row level security;
alter table public.conversations enable row level security;
alter table public.messages enable row level security;
alter table public.documents enable row level security;
alter table public.document_extractions enable row level security;
alter table public.evidence_items enable row level security;
alter table public.timeline_events enable row level security;
alter table public.generated_drafts enable row level security;
alter table public.tasks enable row level security;
alter table public.reminders enable row level security;
alter table public.legal_sources enable row level security;
alter table public.legal_chunks enable row level security;
alter table public.directory_entries enable row level security;
alter table public.consents enable row level security;
alter table public.audit_events enable row level security;

create policy "Users read own profile" on public.users
  for select to authenticated using (id = (select auth.uid()));
create policy "Users update own profile" on public.users
  for update to authenticated using (id = (select auth.uid()))
  with check (id = (select auth.uid()));

create policy "Users manage own matters" on public.matters
  for all to authenticated using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy "Users manage own conversations" on public.conversations
  for all to authenticated using (user_id = (select auth.uid()))
  with check (
    user_id = (select auth.uid())
    and (matter_id is null or exists (
      select 1 from public.matters m where m.id = matter_id and m.user_id = (select auth.uid())
    ))
  );

create policy "Users read own messages" on public.messages
  for select to authenticated using (
    exists (
      select 1 from public.conversations c
      where c.id = conversation_id and c.user_id = (select auth.uid())
    )
  );
create policy "Users add own messages" on public.messages
  for insert to authenticated with check (
    role = 'user' and exists (
      select 1 from public.conversations c
      where c.id = conversation_id and c.user_id = (select auth.uid())
    )
  );

create policy "Users read own documents" on public.documents
  for select to authenticated using (user_id = (select auth.uid()));
create policy "Users delete own documents" on public.documents
  for delete to authenticated using (user_id = (select auth.uid()));
create policy "Users add own documents" on public.documents
  for insert to authenticated with check (
    user_id = (select auth.uid())
    and storage_path like (user_id::text || '/' || id::text || '/%')
    and (matter_id is null or exists (
      select 1 from public.matters m where m.id = matter_id and m.user_id = (select auth.uid())
    ))
  );

create policy "Users read own document extractions" on public.document_extractions
  for select to authenticated using (
    exists (
      select 1 from public.documents d
      where d.id = document_id and d.user_id = (select auth.uid())
    )
  );

create policy "Users manage own evidence" on public.evidence_items
  for all to authenticated using (user_id = (select auth.uid()))
  with check (
    user_id = (select auth.uid())
    and verification_status = 'user_provided_unverified'
    and exists (
      select 1 from public.matters m
      where m.id = matter_id and m.user_id = (select auth.uid())
    )
    and (document_id is null or exists (
      select 1 from public.documents d
      where d.id = document_id and d.user_id = (select auth.uid())
    ))
  );

create policy "Users manage own timeline events" on public.timeline_events
  for all to authenticated using (user_id = (select auth.uid()))
  with check (
    user_id = (select auth.uid())
    and exists (
      select 1 from public.matters m
      where m.id = matter_id and m.user_id = (select auth.uid())
    )
    and (source_document_id is null or exists (
      select 1 from public.documents d
      where d.id = source_document_id and d.user_id = (select auth.uid())
    ))
  );

create policy "Users manage own drafts" on public.generated_drafts
  for all to authenticated using (user_id = (select auth.uid()))
  with check (
    user_id = (select auth.uid())
    and review_status = 'draft_review_required'
    and (matter_id is null or exists (
      select 1 from public.matters m where m.id = matter_id and m.user_id = (select auth.uid())
    ))
  );

create policy "Users manage own tasks" on public.tasks
  for all to authenticated using (user_id = (select auth.uid()))
  with check (
    user_id = (select auth.uid())
    and exists (
      select 1 from public.matters m
      where m.id = matter_id and m.user_id = (select auth.uid())
    )
  );

create policy "Users manage own reminders" on public.reminders
  for all to authenticated using (user_id = (select auth.uid()))
  with check (
    user_id = (select auth.uid())
    and exists (
      select 1 from public.tasks t
      where t.id = task_id and t.user_id = (select auth.uid())
    )
  );

create policy "Authenticated users read verified legal sources" on public.legal_sources
  for select to authenticated using (status = 'verified');
create policy "Authenticated users read verified legal chunks" on public.legal_chunks
  for select to authenticated using (
    exists (
      select 1 from public.legal_sources s
      where s.id = source_id and s.status = 'verified'
    )
  );
create policy "Anyone reads directory entries" on public.directory_entries
  for select to anon, authenticated using (verified_at is not null);

create policy "Users read own consents" on public.consents
  for select to authenticated using (user_id = (select auth.uid()));
create policy "Users create own consents" on public.consents
  for insert to authenticated with check (
    user_id = (select auth.uid())
    and revoked_at is null
  );
create policy "Users read own audit events" on public.audit_events
  for select to authenticated using (user_id = (select auth.uid()));

insert into storage.buckets (id, name, public)
values ('user-documents', 'user-documents', false)
on conflict (id) do update set public = false;

create policy "Users read own stored documents" on storage.objects
  for select to authenticated using (
    bucket_id = 'user-documents'
    and (storage.foldername(name))[1] = (select auth.uid())::text
  );
create policy "Users upload own stored documents" on storage.objects
  for insert to authenticated with check (
    bucket_id = 'user-documents'
    and (storage.foldername(name))[1] = (select auth.uid())::text
  );
create policy "Users update own stored documents" on storage.objects
  for update to authenticated using (
    bucket_id = 'user-documents'
    and (storage.foldername(name))[1] = (select auth.uid())::text
  )
  with check (
    bucket_id = 'user-documents'
    and (storage.foldername(name))[1] = (select auth.uid())::text
  );
create policy "Users delete own stored documents" on storage.objects
  for delete to authenticated using (
    bucket_id = 'user-documents'
    and (storage.foldername(name))[1] = (select auth.uid())::text
  );
