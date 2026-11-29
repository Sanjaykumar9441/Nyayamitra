# NyayaMitra AI — Progress

## Phase 0 — Setup

**Status:** Complete — verified

- Repository layout, environment template, Next.js frontend and FastAPI backend scaffolds are in place.
- Frontend and backend start with their documented commands.
- Frontend lint, type-check, unit tests and end-to-end tests, plus backend lint, type-check and tests, are configured.
- No API keys, real integrations, or legal-source records are included.

## Phase 1 — UX and frontend shell

**Status:** Complete — verified

- Responsive design tokens, locally bundled Inter and Noto Sans Telugu fonts, shared navigation, persistent English/Telugu language selection, high-contrast mode, Radix dialog for urgent help, and legal-information disclaimer.
- UI polish upgrade: persistent light/dark/system themes via `next-themes` (system default), semantic CSS color tokens for both themes and high-contrast variants, and a header theme control on desktop and mobile.
- Refined typography, spacing, surfaces, cards, chat, forms, buttons, dialogs, header and footer. The home hero has an asynchronously loaded Three.js scene with a themed static fallback; 3D is omitted for reduced-motion, low-end and small-screen devices. Other routes remain free of 3D.
- Home, dashboard, assistant, guided intake, draft studio, matters, document, legal-aid, settings, about, sources and disclaimer screens use local demo data.
- Chat, intake and draft flows do not assert unverified law, calculate deadlines, submit forms, or upload documents.
- All 15 MVP routes render in both languages, light/dark themes, and 360 px/desktop widths; browser tests check horizontal overflow, axe critical violations, and text contrast. Chat/help, draft/intake, theme persistence/system default, reduced-motion fallback, and high-contrast behavior are covered.

## Phase 2 — Backend foundation

**Status:** Complete — local/demo verified; live Supabase deployment remains unverified

- Added validated environment configuration, isolated demo bearer tokens, and Supabase Auth JWT verification through the project's JWKS endpoint.
- Added ownership-scoped FastAPI contracts for matters, conversations, consent, uploads/downloads/deletion, evidence, tasks, timelines, verified legal-aid entries and verified source lookup. Unknown or other-user matter/document IDs do not expose records.
- Added SQLite demo persistence and a Supabase PostgREST adapter, plus private local-file and Supabase Storage adapters. Uploads require active, user-owned consent and enforce configured size/type, MIME/signature, safe filename and owner/document storage-path checks.
- Added the Phase 2 Supabase schema migration with RLS, ownership constraints, private storage policies, consent/audit tables and verified-data protections. No legal sources or directory contacts are seeded.
- Added route-template audit events that omit request bodies, tokens, file contents and client IPs, and an in-process fixed-window rate limiter.
- Triage, document analysis, draft generation and export are contract-only and return `501`; later-phase functionality has not been started.

## Phase 3 — Legal knowledge

**Status:** Complete — local/demo pipeline verified; no reviewed legal-source corpus or live AI provider configured

- Added a strict legal-source manifest and CLI ingestion path. Verified sources require a timezone-aware review timestamp and HTTPS on an approved official government domain; sources start unavailable until chunking and indexing finish. Source versions, ingestion timestamps, page/section labels, content hashes and embeddings are retained.
- Added bounded overlapping text chunking and a dependency-free multilingual feature-hash embeddings adapter. Retrieval combines keyword overlap and cosine similarity, and filters to verified/current source versions by official host, authority, jurisdiction and effective date.
- Implemented the authenticated `/api/v1/chat` RAG path. The default mock answer provider returns verbatim source excerpts only; citation validation drops claims not found exactly in cited retrieved passages. No source match or unsupported output returns an explicit cannot-verify response.
- Jurisdiction-sensitive questions ask for the state/union territory before retrieval. Urgent-risk phrases return a safety escalation instead of routine legal retrieval.
- Conversation content is not persisted by default; saving requires explicit `save_conversation: true` or continuation of an already saved conversation.
- Added the additive Supabase legal-knowledge migration and ingestion/retrieval/citation/API tests. Did not seed legal claims, source text, contacts or fabricated records.

## Phase 4 — Documents

**Status:** Backend implementation complete — local/demo verified; frontend hookup, live Supabase migration and Telugu PDF rendering remain unverified

- Added versioned (`1.0.0`), jurisdiction-tagged English/Telugu templates for generic RTI information requests and consumer grievances. Templates include guided field labels, optional attachment descriptions, review warnings, completeness reports, and explicit unreviewed status. They contain no statutes, asserted procedures, fees, deadlines, eligibility claims or outcome promises.
- Added authenticated template listing, draft creation, owner-scoped retrieval, editing and deletion, and per-version revision history. Required fields must be complete before export; saved drafts retain template version and jurisdiction metadata and stay marked `draft_review_required`.
- Added direct PDF and DOCX downloads. English PDF and English/Telugu DOCX output are covered by tests. Telugu PDF export is deliberately rejected unless a Telugu TrueType font is available/configured; complex-script rendering still needs deployment-host verification.
- Replaced the document-analysis placeholder with consent-gated PyMuPDF extraction for selectable PDF text. Extracted pages and page numbers are persisted and returned; processing requires a separate active `document_processing` / `extract_text` consent. Image-only PDFs return `needs_ocr` because OCR is not configured; partial extraction and legal-deadline limitations are surfaced.
- Added SQLite compatibility columns/tables and Supabase migration `003_phase4_documents.sql` for draft metadata and revision snapshots. At Phase 4 completion, the frontend draft screen was still a local prototype; Phase 5 subsequently connected the workspace to the authenticated local demo API.
- Added tests for both templates, required-field gating, editing/revisions/deletion, PDF/DOCX output, page references, re-analysis, processing-consent ownership/revocation, image-only/invalid PDFs and draft ownership.

## Phase 5 — Workspace

**Status:** Complete — local/demo verified; live Supabase migration remains unverified

- Connected the frontend dashboard, matter list/workspace, intake, assistant, drafts, checklist, saved conversations, notes, reference numbers, evidence metadata and legal-aid filters to the authenticated local API.
- Added owner-scoped task listing/creation/updates, matter-note CRUD, saved-conversation retrieval/deletion, evidence listing, filtered draft/document listing and matter workspace JSON export.
- Added additive Supabase migration `004_phase5_workspace.sql` for task metadata and RLS-protected matter notes. It has not been applied to a live Supabase project.
- Kept the legal-aid directory empty unless reviewed records are available. General official portals remain separate; no local contacts or verification dates were invented.
- End-to-end test covers intake → matter → chat → draft → checklist/note → directory. Draft submission is exercised with keyboard Enter, matching the accessible form interaction.

## Phase 6 — Multilingual and accessibility

**Status:** Complete — local/browser checks pass; human Telugu and assistive-technology review remains necessary

- Added English/Telugu parity testing and a six-term plain-language glossary. Telugu legal terms are explicitly marked as not professionally reviewed.
- Added persisted standard/large/extra-large text, user-controlled reduced motion, low-bandwidth static visuals and the existing high-contrast preference to the accessibility settings page.
- Added browser speech adapters for recognition and spoken playback. Recognition requires a separate explicit consent because the browser/provider may process audio; audio is not stored by the app, and the transcript remains editable before submission. Text entry and visible text answers remain the fallback.
- Extended browser tests for accessibility preference persistence, Telugu at 360 px, low-bandwidth static hero, speech-consent gating, and keyboard-only chat/intake/draft submission.
- Automated accessibility checks cover the settings screen; manual screen-reader testing with NVDA/TalkBack and qualified Telugu terminology review have not been performed.

## Phase 7 — Security and testing

**Status:** Implementation and local/demo security checks complete; first-release acceptance remains blocked on reviewed data and deployment validation

- Added owner-scoped matter deletion that removes linked SQLite records and stored document files, and surfaced privacy settings to inspect, open, export/download, and delete saved matters, drafts, documents, and conversations. Users can also revoke active consent.
- Added upload rejection tests for unsupported extensions, MIME mismatch, invalid PDF signatures, and oversized payloads; existing authorization and consent tests cover ownership and revocation.
- Added synthetic legal-answer safety cases for missing jurisdiction, urgent escalation, prompt injection, unsupported claims, and fail-closed behavior. This fixture checks safety invariants, not legal answer accuracy.
- Added browser coverage for consent revocation, JSON export, matter deletion, and Telugu assistant text wrapping at 360 px. Fixed narrow-screen Telugu heading overflow and aligned the high-contrast test with the actual header control.
- Production-readiness acceptance criteria are not all met: no reviewed legal-source corpus or verified local legal-aid dataset is available, live deployment settings have not been independently verified from this repository, and human Telugu/screen-reader review is still required.

## Supabase Authentication Implementation

**Status:** Implemented and locally verified; live Supabase/Brevo integration and two-account isolation tests remain pending

- Added Supabase browser auth with PKCE signup/login, email verification callback, password reset and update, cookie-backed session persistence/refresh, and logout. `NEXT_PUBLIC_AUTH_MODE=demo` preserves existing demo behavior; real auth is enabled only with `NEXT_PUBLIC_AUTH_MODE=supabase`.
- Added Next.js middleware protection for dashboard, assistant, intake, drafts, matters, documents, workspace and settings routes. The API client sends the current Supabase access token instead of creating demo tokens in real-auth mode.
- Tightened production JWT validation to require the project's issuer, `authenticated` audience, an authenticated role, and a non-anonymous user. Demo JWTs remain disabled only when `APP_DEMO_MODE=false`.
- Added authenticated `/api/v1/profile` read/update endpoints with email kept server-managed, additive profile columns and an `auth.users` synchronization trigger in migration `005_auth_profiles.sql`. Existing data APIs continue to filter by the verified principal's user ID while using the server-only service role for database requests.
- Supabase Storage now uses the public anon/publishable API key plus each request's verified user JWT; service-role credentials are no longer used for file operations, so the existing per-user Storage RLS policies are enforced.
- Added `AUTH_SETUP.md` with Vercel/Render environment placement, Supabase redirect configuration, Brevo SMTP settings, migration order and live acceptance steps. Never add the service-role key to Vercel or frontend variables.
- The repository remains in demo mode by default. Do not switch `APP_DEMO_MODE=false` until migration `005`, both deployment configurations and live signup/verification/login/refresh/logout/reset/profile/ownership/storage checks are complete.
- The user reports that a Supabase project exists and four SQL operations were run. This session cannot inspect that project's migration history or Brevo SMTP state; apply migration `005` after verifying migrations `001`–`004` are present, then test email delivery and the complete flow with two test accounts.
- Live deployment smoke check (2026-11-27): Vercel `/auth` now renders signup, sign-in, and password-reset controls. Anonymous visits to `/dashboard`, `/assistant`, and `/settings` redirect to `/auth`; the Supabase Auth settings endpoint reached with the deployed public client key returned HTTP 200. Render `/health` and `/openapi.json` return HTTP 200, while unauthenticated `/api/v1/profile` returns HTTP 401. This verifies frontend Supabase mode and project reachability, but not a real user login, SMTP delivery, or the backend's `APP_DEMO_MODE` value; those require a controlled signup/email or access to service configuration.
- Gemini is not yet integrated in this repository: `GEMINI_API_KEY` and `LLM_PROVIDER` occur only in `.env.example`, while `backend/app/main.py` always defaults to `MockGroundedAnswerProvider`. Adding a Gemini key in Render alone will not enable generated answers; a reviewed provider adapter and configuration are still required.

## What is real, mocked, and still needs configuration

| Area | Status |
| --- | --- |
| Frontend | Real Next.js app and responsive pages; local translations, font assets, and browser-persisted language, accessibility, and theme preferences. Browser speech APIs are optional and have text fallbacks. |
| Backend | FastAPI bearer-authenticated APIs with SQLite/private local storage in demo mode. Supabase Auth JWT, PostgREST and private Storage adapters are implemented but not exercised against a live project. |
| Chat, intake and drafts | The connected workspace uses the local authenticated demo API. Chat retrieves only reviewed, verified source excerpts and fails closed if none apply; no external LLM or legal interpretation is enabled. Triage remains `501`. Draft and document APIs are connected to the frontend. |
| Legal sources | Ingestion, chunking, retrieval, metadata filters, citation validation and the API are implemented. No source corpus is seeded, so the demo cannot provide a grounded legal answer until reviewed sources are ingested. |
| Directory | The API filters to verified entries, but no contacts are seeded. |
| Credentials and deployment | Demo works without external keys. The user reports a Supabase project and four SQL operations, but the live schema, SMTP delivery, migrations and deployment variables were not independently verified. Apply migration 005 and run live checks before enabling production auth. Production Supabase configuration and a shared rate limiter for multi-instance deployment remain deployment work. No secret values are in the repository. |

## Verification run

- Frontend: `npm run lint`, `npm run typecheck`, `npm run test` (2 tests), `npm run test:e2e` (8 tests), and `npm run build` pass. The Playwright matrix covers all 120 combinations of 15 routes × 2 languages × 2 themes × 2 viewport sizes (360 px and 1440 px), with no horizontal overflow, critical axe violations, or axe text-contrast violations. Targeted high-contrast checks also pass in both themes.
- Backend: `python -m ruff check app tests`, `python -m ruff format --check app tests`, and `python -m mypy app` pass; `python -m pytest` reports 22 passed with one Starlette/httpx deprecation warning.
- Phase 3 live smoke test: `python -m uvicorn app.main:app --host 127.0.0.1 --port 8766`; `/health` and `/docs` returned HTTP 200, demo auth returned 201, and `/api/v1/chat` returned HTTP 200 with `needs_verification` and zero sources as expected for an empty corpus. The smoke-test guest row was removed.
- Existing local SQLite demo DB initialized with the added Phase 3 columns (`ingested_at`, `chunk_index`, `content_hash`); source-ingestion CLI help was verified.
- At Phase 3, Supabase migrations 001/002 were reviewed but not executed or integration-tested because no Supabase project/credentials or local SQL migration validator were configured.
- Phase 4: `python -m ruff check app tests`, `python -m ruff format --check app tests`, `python -m mypy app`, and `python -m pytest` pass; pytest reports 28 passed with five Starlette/httpx deprecation warnings. A temporary backend server returned HTTP 200 for `/health` and `/docs`.
- Phase 4 integration tests verify English PDF output and Unicode Telugu DOCX output. No Telugu TrueType font was available in the local environment, so Telugu PDF export returned the documented 422 response; no live visual rendering check was possible.
- Supabase migration `003_phase4_documents.sql` has not been applied or integration-tested because no Supabase project/credentials are configured.
- Phase 5 backend: `python -m ruff check app tests`, `python -m ruff format --check app tests`, `python -m mypy app`, and `python -m pytest` pass; pytest reports 29 passed with five Starlette/httpx deprecation warnings.
- Phase 5 frontend: `npm run lint`, `npm run typecheck`, and `npm run test` pass (2 unit tests). `npm run test:e2e` passes all 8 tests, including the 120-case route matrix; the finalized connected-flow draft submission assertion also passes in a targeted rerun.
- Supabase migration `004_phase5_workspace.sql` has not been applied or integration-tested because no Supabase project/credentials are configured.
- Phase 6 frontend: `npm run lint`, `npm run typecheck`, and `npm run test` pass (4 tests, including English/Telugu key parity and speech-unavailable fallback). Targeted Playwright checks pass for preference persistence, Telugu text sizing/overflow, axe critical and contrast results, speech consent, and keyboard-only chat/intake/drafting.
- Frontend dependencies: `npm audit` reports 0 vulnerabilities.
- The production build succeeds and reports 123 kB first-load JavaScript for the home route. The dynamically loaded 3D scene/runtime chunks total 945,625 bytes raw (249,545 bytes gzip; 207,872 bytes Brotli); they are not part of the initial route bundle.
- Phase 7 backend: `.\.venv\Scripts\python.exe -m ruff check app tests`, `.\.venv\Scripts\python.exe -m ruff format --check app tests`, `.\.venv\Scripts\python.exe -m mypy app`, and `.\.venv\Scripts\python.exe -m pytest` pass; pytest reports 37 passed. Six Starlette deprecation warnings remain in dependencies/framework status-code constants.
- Phase 7 frontend: `npm run lint`, `npm run typecheck`, `npm run test` (4 tests), and `npm run build` pass. The final Playwright suite passes all 12 tests, including the 120-case route/language/theme/viewport matrix, accessibility checks, privacy flows, and keyboard workflows. The matrix checks no horizontal overflow and zero axe critical or color-contrast violations.
- `npm audit --omit=dev` reports 0 vulnerabilities.
- Supabase auth update: `.\.venv\Scripts\python.exe -m ruff check app tests`, `.\.venv\Scripts\python.exe -m ruff format --check app tests`, `.\.venv\Scripts\python.exe -m mypy app`, and `.\.venv\Scripts\python.exe -m pytest` pass; pytest reports 43 passed. New tests cover accepted/rejected Supabase JWT roles, profile persistence/field restrictions, and authenticated Storage headers.
- Supabase auth update: `npm run lint`, `npm run typecheck`, `npm run test` (6 tests), `npm run test:e2e` (13 tests; the 120-combination route matrix plus auth-demo, privacy and accessibility workflows), and `npm run build` pass. Auth-specific live email flows and two-account tests still require the user's configured project.
- `npm audit` and `npm audit --omit=dev` both report 0 vulnerabilities after updating the affected Vite dependency.

## Decisions and assumptions

- Applied the stated defaults: NyayaMitra AI working name, English and Telugu, consumer grievance and RTI examples, guest demo mode, mock assistant, system theme preference and Andhra Pradesh as a configurable pilot label.
- The 3D scene is intentionally disabled at widths up to 720 px, for reduced-motion preference, and on detected low-end devices; those users get the static themed artwork. This keeps small-screen interaction and form/legal-reading routes lightweight.
- Because this phase has no reviewed directory dataset, legal-aid entries link only to official portals identified in the specification; no local offices, phone numbers, hours, or verification dates are fabricated.
- “Emergency help” links to the listed official NALSA portal and explicitly says no emergency telephone number has been verified for this demo.
- Demo auth uses a random signing secret per server process unless `DEMO_AUTH_SECRET` is configured; demo tokens do not survive restart by default. Local SQLite and uploaded files are stored under `backend/.data`.
- The Supabase JWT verifier requires project Auth tokens signed with ES256 or RS256; legacy HS256 tokens are not accepted.
- Production PostgREST database requests use the server-only Supabase service-role key, which bypasses RLS; route-level user and ownership filters therefore remain mandatory. Storage uses the caller's user JWT so its per-user RLS policies apply. These policies still need live project validation.
- The rate limiter is process-local and IP-keyed; production multi-instance deployment requires a shared limiter.
- The default embedding implementation is deterministic feature hashing, not a pretrained legal/multilingual embedding model; retrieval relevance has only synthetic fixture coverage. The mock answer provider quotes exact source text and does not synthesize interpretations. A real model/provider and reviewed source corpus require separate configuration and evaluation.
- The built-in prototype uses a small translation context rather than routing each locale under a prefix, preserving the requested page paths while allowing an in-page language switch.
- The Phase 4 templates are deliberately generic, unreviewed starting points. Telugu template wording has not received qualified legal-language review; the API exposes this status and advises confirmation of the correct authority and current procedure.
- Text extraction is limited to digital/selectable PDF text, 300 pages, and 500,000 extracted characters. No OCR is configured. Extracted dates are explicitly not represented as legal deadlines.
- English PDF export uses ReportLab's built-in font. Telugu PDF export requires `NYAYAMITRA_TELUGU_FONT` or an available known system font, and glyph shaping/coverage must be checked on the actual deployment host. DOCX output preserves Unicode text but does not embed a font.
- The connected workspace uses the authenticated local demo API for draft and document workflows; it is not connected to a live Supabase deployment.

## Remaining before production

- Ingest a small set of primary official sources only after qualified review, and evaluate retrieval/citation quality against a reviewed English/Telugu question set.
- Select and configure a real embeddings/LLM provider only after reviewing its privacy, retention, training-use, regional-processing and contractual terms; add grounded-output evaluation before enabling generated answers.
- Verify Supabase migrations 001–004 are present, apply `005_auth_profiles.sql`, and integration-test the Supabase database and user-JWT Storage adapters against the configured project.
- Configure and validate Brevo SMTP, production auth redirects, database, storage, TLS, backups and a shared rate limiter; complete live signup, verification, session, password reset, profile and two-account isolation tests before disabling demo mode.
- Verify Andhra Pradesh/District Legal Services Authority contacts and the applicable official service paths before presenting local referrals as verified.
- Have a qualified reviewer validate Telugu legal terminology and accessibility with assistive technology.
- Configure and verify a Telugu TrueType font for PDF generation, including visual Telugu shaping; configure OCR only if reviewed, tested OCR becomes available.
