"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { getSupabaseBrowserClient } from "@/lib/supabase/client";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useLanguage } from "@/lib/language";

export default function ResetPasswordPage() {
  const { t } = useLanguage();
  const [password, setPassword] = useState("");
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
    const { error: updateError } = await supabase.auth.updateUser({ password });
    setPending(false);
    if (updateError) setError(updateError.message);
    else setNotice(t("passwordUpdated"));
  }

  return (
    <div className="page page-narrow">
      <h1>{t("resetPassword")}</h1>
      <Card>
        <form className="form-stack" onSubmit={submit}>
          <label className="form-field">
            <span>{t("newPassword")}</span>
            <input autoComplete="new-password" minLength={8} onChange={(event) => setPassword(event.target.value)} required type="password" value={password} />
          </label>
          {error && <p role="alert">{error}</p>}
          {notice && <p role="status">{notice}</p>}
          <Button disabled={pending} type="submit">{pending ? t("loading") : t("saveChanges")}</Button>
          <Link className="text-link" href="/auth">{t("signIn")}</Link>
        </form>
      </Card>
    </div>
  );
}
