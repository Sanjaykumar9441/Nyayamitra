alter table public.legal_sources
  add column if not exists ingested_at timestamptz not null default now();

alter table public.legal_chunks
  add column if not exists chunk_index integer not null default 0,
  add column if not exists content_hash text not null default '';

create index if not exists legal_chunks_source_version_idx
  on public.legal_chunks (source_id, version, chunk_index);
