"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useLanguage } from "@/lib/language";
import { getSupabaseBrowserClient } from "@/lib/supabase/client";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/lib/supabase/auth-provider";

function safeNextPath(): string {
  const requested = new URLSearchParams(window.location.search).get("next");
  return requested?.startsWith("/") && !requested.startsWith("//") ? requested : "/dashboard";
}

export default function AuthPage() {
  const { t } = useLanguage();
  const { enabled, user, loading } = useAuth();
  const [mode, setMode] = useState<"signIn" | "signUp" | "forgot">("signIn");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPending(true);
    setError("");
    setNotice("");
    const supabase = getSupabaseBrowserClient();
    if (!supabase) {
      setError(t("authNotConfigured"));
      setPending(false);
      return;
    }

    if (mode === "signIn") {
      const { data, error: signInError } = await supabase.auth.signInWithPassword({ email, password });
      setPending(false);
      if (signInError) {
        setError(signInError.message);
        return;
      }
      if (!data.session) {
        setError(t("verificationRequired"));
        return;
      }
      window.location.assign(safeNextPath());
    } else if (mode === "signUp") {
      const { data, error: signUpError } = await supabase.auth.signUp({
        email,
        password,
        options: {
          data: { full_name: fullName.trim() || undefined },
          emailRedirectTo: `${window.location.origin}/auth/callback`,
        },
      });
      setPending(false);
      if (signUpError) {
        setError(signUpError.message);
        return;
      }
      if (data.session) window.location.assign(safeNextPath());
      else setNotice(t("verificationSent"));
    } else {
      const { error: resetError } = await supabase.auth.resetPasswordForEmail(email, {
        redirectTo: `${window.location.origin}/auth/callback?next=/auth/reset`,
      });
      setPending(false);
      if (resetError) setError(resetError.message);
      else setNotice(t("resetEmailSent"));
    }
  }

  if (!enabled) {
    return (
      <div className="page page-narrow">
        <h1>{t("signInUnavailable")}</h1>
        <p className="lead">{t("guestMode")}</p>
        <Link className="button button-primary" href="/dashboard">{t("dashboardTitle")}</Link>
      </div>
    );
  }

  if (loading) return <div className="page page-narrow" role="status">{t("loading")}</div>;
  if (user) {
    return (
      <div className="page page-narrow">
        <h1>{t("signedIn")}</h1>
        <p className="lead">{user.email}</p>
        <Link className="button button-primary" href="/dashboard">{t("dashboardTitle")}</Link>
      </div>
    );
  }

  return (
    <div className="page page-narrow">
      <p className="eyebrow">{t("brand")}</p>
      <h1>{mode === "signUp" ? t("createAccount") : mode === "forgot" ? t("forgotPassword") : t("signIn")}</h1>
      <Card>
        <form className="form-stack" onSubmit={submit}>
          {mode === "signUp" && (
            <label className="form-field">
              <span>{t("fullName")}</span>
              <input autoComplete="name" maxLength={120} onChange={(event) => setFullName(event.target.value)} value={fullName} />
            </label>
          )}
          <label className="form-field">
            <span>{t("email")}</span>
            <input autoComplete="email" onChange={(event) => setEmail(event.target.value)} required type="email" value={email} />
          </label>
          {mode !== "forgot" && (
            <label className="form-field">
              <span>{t("password")}</span>
              <input autoComplete={mode === "signUp" ? "new-password" : "current-password"} minLength={mode === "signUp" ? 8 : undefined} onChange={(event) => setPassword(event.target.value)} required type="password" value={password} />
            </label>
          )}
          {error && <p role="alert">{error}</p>}
          {notice && <p role="status">{notice}</p>}
          <Button disabled={pending} type="submit">
            {pending ? t("loading") : mode === "signUp" ? t("createAccount") : mode === "forgot" ? t("sendResetLink") : t("signIn")}
          </Button>
        </form>
        <div className="inline-actions">
          {mode !== "signIn" && <button className="text-link" onClick={() => { setMode("signIn"); setError(""); setNotice(""); }} type="button">{t("signIn")}</button>}
          {mode !== "signUp" && <button className="text-link" onClick={() => { setMode("signUp"); setError(""); setNotice(""); }} type="button">{t("createAccount")}</button>}
          {mode === "signIn" && <button className="text-link" onClick={() => { setMode("forgot"); setError(""); setNotice(""); }} type="button">{t("forgotPassword")}</button>}
        </div>
      </Card>
    </div>
  );
}
