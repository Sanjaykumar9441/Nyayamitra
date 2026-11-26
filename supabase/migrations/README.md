# Supabase migrations

`001_phase2_backend_foundation.sql` creates the Part A §10 data tables, indexes,
auth-user profile trigger, row-level security policies, and a private
`user-documents` Storage bucket. `002_legal_knowledge.sql` adds the legal-source
ingestion timestamp, chunk index/hash metadata and retrieval index. Apply both
in order to a configured Supabase project before starting the backend with
`APP_DEMO_MODE=false`.

The migrations contain no user, legal-source, directory, or demo seed data.
Legal-source rows are ingested by the backend CLI only after authoritative
source metadata and verification status are reviewed. Directory rows require
their own authoritative-source review.
