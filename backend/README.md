# NyayaMitra backend

The API requires Supabase Auth and Supabase project configuration; demo-token
authentication and `APP_DEMO_MODE` have been removed. The configured production
answer provider is Gemini. Use `LLM_PROVIDER=mock` only for isolated
development/tests that explicitly select the local excerpt provider.

## Run locally

Configure `SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, and
`SUPABASE_SERVICE_ROLE_KEY` in the backend process environment. The default
`LLM_PROVIDER=gemini` also requires `GEMINI_API_KEY`. To run without making
Gemini requests, explicitly set `LLM_PROVIDER=mock`.

From `backend`:

```powershell
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Never expose `SUPABASE_SERVICE_ROLE_KEY` or `GEMINI_API_KEY` to the browser or
commit them to source control.

## Supabase setup and data isolation

Apply migrations `001` through `005` from `supabase/migrations`. The API
validates Supabase Auth tokens using the project's JWKS endpoint and accepts
authenticated, non-anonymous ES256 or RS256 tokens. Legacy HS256 project tokens
are not accepted.

The backend uses service-role credentials for PostgREST database requests,
which bypass Supabase RLS. Every private query therefore filters by the
authenticated user's ID and verifies matter/document ownership. Storage
requests use the caller's verified user JWT so the per-user Storage RLS
policies apply. Never remove the server-side ownership checks.

## Legal knowledge and Gemini

`POST /api/v1/chat` is authenticated and ownership-scoped. Retrieval filters
for human-reviewed source records on official HTTPS domains, then ranks chunks
with keyword and local hash-embedding similarity. The Gemini adapter is
extractive: it selects up to three complete retrieved passages verbatim and
returns their chunk IDs. Citation validation drops anything that is not an
exact retrieved passage. Unsupported output fails closed; no matching passage
returns a cannot-verify response without calling Gemini.

No legal records are seeded. Chat cannot provide grounded answers until
reviewed sources are ingested. Source material must be obtained and checked by
a qualified reviewer; the app does not fetch or scrape source websites.

Ingest one UTF-8 JSON manifest from reviewed-source material:

```powershell
python -m app.services.ingest_legal_sources path\to\reviewed-source.json
```

The manifest has source metadata (`title`, `authority`, HTTPS `url`,
`jurisdiction`, `document_type`, `publication_date`, `effective_date`,
`last_verified_at`, `version`, `status`) and a non-empty `sections` array of
`text` plus optional `page_or_section`. Verified manifests require a
timezone-aware `last_verified_at` and an approved official government domain.
Set `status` to `unverified` until a qualified human has reviewed the source;
unverified records are never retrieved. Source versions are retained and
retrieval uses only active versions. Do not ingest personal or confidential
documents as legal sources.

Conversation content is not persisted unless `save_conversation` is explicitly
true or the request continues an existing saved conversation. The process-local
rate limiter is intended for a single-instance prototype; multi-instance
production needs a shared rate-limit backend.

## Other API scope

The API includes authenticated profile, matters, conversations, consent,
document upload/download/deletion, evidence, tasks, timelines, legal-aid and
source endpoints. Triage and some later-phase contracts remain
`501 phase_not_implemented`. See `PROGRESS.md` for current implementation
status and unverified deployment dependencies.

Uploads require an active user-owned consent ID in
`X-Document-Processing-Consent` and a filename in `X-Document-Filename`.
Accepted MIME types and size are configured by `ALLOWED_UPLOAD_TYPES` and
`MAX_UPLOAD_MB`.

## Quality checks

```powershell
python -m ruff check app tests
python -m mypy app
python -m pytest
```
