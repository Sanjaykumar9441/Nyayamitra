# NyayaMitra backend

The backend runs without external credentials. In demo mode, SQLite stores
metadata and a private local directory stores uploaded files. In configured mode,
the API uses Supabase Auth JWTs, PostgREST and the private Storage bucket. The
legal-knowledge pipeline uses deterministic local hash embeddings and a
quote-only mock answer provider unless a reviewed integration is added later.

## Run locally

From `backend`:

```powershell
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Demo mode is enabled by default (`APP_DEMO_MODE=true`). Create an isolated guest
principal with `POST /api/v1/auth/demo`; then send its `access_token` as a Bearer
token to protected routes. Demo tokens are signed using a process-local random
secret unless `DEMO_AUTH_SECRET` is configured. Local SQLite and uploaded files
are written under `backend/.data` unless `DEMO_DATA_DIRECTORY` is set.

## Supabase setup

Apply `001_phase2_backend_foundation.sql`, then
`002_legal_knowledge.sql` from `supabase/migrations` to the configured Supabase
project using its migration tooling. Set `APP_DEMO_MODE=false`,
`SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, and
`SUPABASE_SERVICE_ROLE_KEY` in the backend environment. The service-role key is
backend-only and must never be exposed to the browser.
The JWT verifier accepts Supabase Auth tokens signed with ES256 or RS256 via the
project JWKS endpoint; legacy HS256 project tokens are not accepted.

The backend uses service-role credentials for database and Storage requests,
which bypass Supabase RLS. Therefore, every private API query also filters by
the authenticated user's ID and verifies matter/document ownership before
reading or writing. The migration enables RLS for direct user access and scopes
the private Storage bucket to the user's UUID path. Never remove the server-side
ownership checks.

## Legal knowledge (Phase 3)

`POST /api/v1/chat` is authenticated and ownership-scoped. It filters to
human-reviewed source records on HTTPS official domains, applies authority,
jurisdiction, status and effective-date filters, ranks chunks using keyword and
local hash-embedding similarity, and accepts only exact quoted claims tied to a
retrieved chunk. Unsupported or uncited claims are discarded. The default mock
provider returns a verbatim excerpt only; it does not interpret law. Empty
retrieval returns a clear "couldn't verify" response. Jurisdiction-sensitive
questions request the missing state/union territory, and urgent-risk wording
returns a safety notice instead of routine retrieval.

No legal records are seeded. Chat therefore reports that it cannot verify until
reviewed sources are ingested. Source material must be obtained and checked by a
qualified reviewer; the app does not fetch or scrape source websites.

Ingest one UTF-8 JSON manifest from reviewed-source material:

```powershell
python -m app.services.ingest_legal_sources path\to\reviewed-source.json
```

The manifest has source metadata (`title`, `authority`, HTTPS `url`,
`jurisdiction`, `document_type`, `publication_date`, `effective_date`,
`last_verified_at`, `version`, `status`) and a non-empty `sections` array of
`text` plus optional `page_or_section`. Verified manifests require a timezone-aware `last_verified_at` and an approved
official government domain (including the official domains listed in the
specification). Set `status` to `unverified` until a qualified human has reviewed
the source; unverified records are never retrieved.
Source versions are retained; retrieval only uses chunks matching the currently
active version. Do not ingest personal or confidential documents as legal
sources.

Conversation content is not persisted unless `save_conversation` is explicitly
true or the request continues an existing saved conversation. The default
provider is local-only; no external LLM or embeddings service is configured.

Phase 2 APIs also include demo token issuance, matters, conversations list,
consent recording and revocation, user-owned document upload/download/deletion,
evidence metadata, tasks, timelines, verified legal-aid listing and verified
source lookup. `/triage`, document analysis, and draft generation/export have
typed API contracts but remain `501 phase_not_implemented`; those belong to
later phases.

Document upload sends the file bytes as the request body, the filename in
`X-Document-Filename`, and a valid consent ID in
`X-Document-Processing-Consent`. Accepted MIME types and size are configured by
`ALLOWED_UPLOAD_TYPES` and `MAX_UPLOAD_MB`.

The in-process fixed-window rate limiter is intended for a single-instance
prototype. Production multi-instance deployments need a shared rate-limit
backend. Audit events record route templates, actor IDs and status-independent
request metadata; request bodies, tokens, file contents and client IPs are not
stored in the audit table.

## Quality checks

```powershell
python -m ruff check app tests
python -m mypy app
python -m pytest
```

The migrations do not seed legal sources or directory contacts. Document
analysis/export and additional workspace workflows remain outside Phase 3.
