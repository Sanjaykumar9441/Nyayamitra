# Supabase Authentication and Gemini Setup

The application now requires Supabase Auth; demo authentication and
`APP_DEMO_MODE` have been removed. The backend also requires Supabase database
configuration and defaults to the Gemini provider.

## Supabase Auth and Brevo SMTP

Apply migrations `001` through `005` in order. If `001` through `004` are
already applied, apply only `supabase/migrations/005_auth_profiles.sql`.

In Supabase Dashboard:

1. Under **Authentication → URL Configuration**, set the Site URL to
   `https://getnyayamitra.vercel.app` and add redirect URLs for
   `https://getnyayamitra.vercel.app/auth/callback` and
   `http://localhost:3000/auth/callback`.
2. Under **Authentication → Sign In / Providers → Email**, enable email
   confirmation.
3. Configure custom SMTP with Brevo's SMTP host `smtp-relay.brevo.com`, port
   `587` (STARTTLS), the SMTP login shown by Brevo, and a Brevo-generated SMTP
   key. This is not the Brevo API key. Use a sender address verified in Brevo;
   authenticate a domain you control for production mail delivery.
4. Send a test verification and password-reset email to an address you control.
   This repository cannot inspect Supabase SMTP settings or confirm delivery.

## Deployment environment variables

Set these in **Vercel → Project → Settings → Environment Variables** for each
environment you intend to use, then redeploy the frontend:

```text
NEXT_PUBLIC_SUPABASE_URL=https://<your-project-ref>.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=<Supabase anon-or-publishable key>
NEXT_PUBLIC_API_BASE_URL=https://<your-render-service>.onrender.com/api/v1
```

Set these in **Render → API service → Environment**, then redeploy the backend:

```text
FRONTEND_URL=https://getnyayamitra.vercel.app
SUPABASE_URL=https://<your-project-ref>.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=<same Supabase anon-or-publishable key>
SUPABASE_SERVICE_ROLE_KEY=<Supabase service-role key>
STORAGE_BUCKET=user-documents
LLM_PROVIDER=gemini
GEMINI_API_KEY=<Google AI Studio API key>
GEMINI_MODEL=gemini-2.5-flash
```

The service-role key and Gemini API key are backend-only secrets. Do not put
them in Vercel, a `NEXT_PUBLIC_*` variable, source control, or chat. For local
development, put the frontend values in `frontend/.env.local` and configure the
backend environment separately; the backend does not automatically load `.env`
files.

Gemini currently selects complete, verbatim passages from the retrieved
human-reviewed official-source corpus. It does not paraphrase or independently
interpret law. Claims are still checked against retrieved text, and no sources
means no Gemini request and an explicit cannot-verify response. The repository
contains no reviewed legal-source corpus, so configuring the key alone will not
produce a legal answer.

## Verify the deployed setup

1. Confirm migrations `001`–`005` exist in the intended Supabase project.
2. Register a test account, verify its email, sign in, refresh a protected page,
   sign out, and verify password reset.
3. Use two test accounts to verify that matters, documents, profiles and
   private Storage objects cannot be accessed across users.
4. Check Render logs for successful startup and exercise an authenticated chat
   request only after reviewed source passages have been ingested. Never log or
   share API keys or access tokens.

Local tests use an injected test identity and local storage; they do not
authenticate against Supabase, send Brevo mail, or call Gemini. Live service
configuration and those end-to-end flows must be verified in the deployments.
