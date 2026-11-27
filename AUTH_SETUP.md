# Supabase Authentication Setup

The application supports both the local demo and Supabase Auth. Keep `APP_DEMO_MODE=true`
and `NEXT_PUBLIC_AUTH_MODE=demo` until the Supabase schema and deployment variables below
are ready. Never put the service-role key in the frontend or in source control.

## 1. Apply the profile migration

In Supabase Dashboard → **SQL Editor**, confirm migrations `001` through `004` have already
been applied. Since those four were previously run, apply only
`supabase/migrations/005_auth_profiles.sql`. It adds profile fields and syncs verified
Supabase Auth user email/name changes into `public.users`. Do not re-run earlier
non-idempotent migrations.

The existing private `user-documents` bucket and its user-folder policies are defined by
migration `001`. The backend now sends each caller's verified Supabase access token to
Storage; it no longer uses the service-role key for file operations.

## 2. Configure Supabase Auth and Brevo SMTP

In Supabase Dashboard:

1. Open **Authentication → URL Configuration**. Set the Site URL to
   `https://getnyayamitra.vercel.app` and add these Redirect URLs:
   `https://getnyayamitra.vercel.app/auth/callback` and
   `http://localhost:3000/auth/callback`.
2. In **Authentication → Sign In / Providers → Email**, enable email confirmation so
   unverified signups cannot receive an authenticated session.
3. Open **Project Settings → Authentication → SMTP Settings** (label may appear under
   Authentication settings), enable custom SMTP and use:
   - Host: `smtp-relay.brevo.com`
   - Port: `587` (STARTTLS)
   - Username: the SMTP login shown in Brevo, not your Brevo account email
   - Password: the Brevo-generated SMTP key, not a Brevo API key
   - Sender: an address on a domain authenticated in Brevo
4. Save settings, then use Supabase Auth to send a verification email and a password-reset
   email to an address you control. Check delivery and spam folders. This repository cannot
   inspect the Supabase SMTP settings or prove delivery.

## 3. Add deployment environment variables

Set these in **Vercel → Project → Settings → Environment Variables** for Production (and
Preview only if you intend to test there), then redeploy the frontend:

```text
NEXT_PUBLIC_AUTH_MODE=supabase
NEXT_PUBLIC_SUPABASE_URL=https://<your-project-ref>.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=<Supabase anon-or-publishable key>
NEXT_PUBLIC_API_BASE_URL=https://<your-render-service>.onrender.com/api/v1
```

Set these in **Render → your API service → Environment**, then redeploy the backend:

```text
APP_DEMO_MODE=false
FRONTEND_URL=https://getnyayamitra.vercel.app
SUPABASE_URL=https://<your-project-ref>.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=<the same Supabase anon-or-publishable key>
SUPABASE_SERVICE_ROLE_KEY=<Supabase service_role JWT key>
STORAGE_BUCKET=user-documents
```

The frontend Supabase URL/key are public client configuration. The service-role JWT key is
a backend-only secret: add it only in Render's secret environment, never in Vercel, a
`NEXT_PUBLIC_*` variable, or a committed file. For local work, use
`frontend/.env.local` for the four Vercel variables and the backend process environment for
the Render variables; the backend does not automatically load `.env` files.

## 4. Verify before opening real accounts to users

After both deployments finish:

1. Register a test account; verify the email link returns to `/auth/callback`, then sign in.
2. Refresh a protected route and confirm the session persists; sign out and confirm the
   same route redirects to `/auth`.
3. Request a password reset; follow the email link, set a new password, and sign in again.
4. Save a profile name and confirm it remains after signing out and in.
5. Test data isolation with two test accounts. Confirm the second account cannot read or
   delete the first account's matter/document, and cannot download the first account's
   private Storage object.
6. Upload and download a test document using explicit consent, and verify in Supabase that
   its object path starts with the owning user's UUID.

Only switch `APP_DEMO_MODE=false` after migration `005` is applied, the backend has all
required Render values, the frontend has Supabase auth configured, and the complete flow
above passes. The current local tests verify code paths and ownership guards; they do not
replace a live two-account test against your Supabase, Brevo, Vercel and Render projects.
