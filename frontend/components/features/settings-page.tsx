"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { apiDownload, apiRequest, type Consent, type Conversation, type Document, type Draft, type Matter, type Profile } from "@/lib/api";
import { useLanguage, type TextSize } from "@/lib/language";
import { useAuth } from "@/lib/supabase/auth-provider";

export function SettingsPage() {
  const { enabled: authEnabled } = useAuth();
  const {
    highContrast,
    lowBandwidth,
    locale,
    reducedMotion,
    setHighContrast,
    setLowBandwidth,
    setReducedMotion,
    setTextSize,
    t,
    textSize,
  } = useLanguage();
  const [matters, setMatters] = useState<Matter[]>([]);
  const [drafts, setDrafts] = useState<Draft[]>([]);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [consents, setConsents] = useState<Consent[]>([]);
  const [loading, setLoading] = useState(true);
  const [pendingId, setPendingId] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [profile, setProfile] = useState<Profile | null>(null);
  const [displayName, setDisplayName] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([
      apiRequest<Matter[]>("/matters"),
      apiRequest<Draft[]>("/drafts"),
      apiRequest<Document[]>("/documents"),
      apiRequest<Conversation[]>("/conversations"),
      apiRequest<Consent[]>("/consents"),
      authEnabled ? apiRequest<Profile>("/profile") : Promise.resolve(null),
    ])
      .then(([loadedMatters, loadedDrafts, loadedDocuments, loadedConversations, loadedConsents, loadedProfile]) => {
        if (!active) return;
        setMatters(loadedMatters);
        setDrafts(loadedDrafts);
        setDocuments(loadedDocuments);
        setConversations(loadedConversations);
        setConsents(loadedConsents);
        setProfile(loadedProfile);
        setDisplayName(loadedProfile?.display_name ?? "");
      })
      .catch((reason: unknown) => {
        if (active) setError(reason instanceof Error ? reason.message : t("saveFailed"));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [authEnabled, t]);

  async function saveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPendingId("profile");
    setError("");
    setNotice("");
    try {
      const updated = await apiRequest<Profile>("/profile", {
        method: "PATCH",
        body: JSON.stringify({ display_name: displayName }),
      });
      setProfile(updated);
      setDisplayName(updated.display_name ?? "");
      setNotice(t("profileSaved"));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t("saveFailed"));
    } finally {
      setPendingId("");
    }
  }

  const terms = [
    [t("glossaryMatter"), t("glossaryMatterDefinition")],
    [t("glossarySource"), t("glossarySourceDefinition")],
    [t("glossaryConsent"), t("glossaryConsentDefinition")],
    [t("glossaryEvidence"), t("glossaryEvidenceDefinition")],
    [t("glossaryDraft"), t("glossaryDraftDefinition")],
    [t("glossaryJurisdiction"), t("glossaryJurisdictionDefinition")],
  ];

  async function download(path: string, filename: string) {
    setPendingId(filename);
    setError("");
    try {
      const blob = await apiDownload(path);
      const url = window.URL.createObjectURL(blob);
      const link = window.document.createElement("a");
      link.href = url;
      link.download = filename;
      link.click();
      window.URL.revokeObjectURL(url);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t("saveFailed"));
    } finally {
      setPendingId("");
    }
  }

  async function deleteItem(kind: "matter" | "draft" | "document" | "conversation", id: string, label: string) {
    if (!window.confirm(`${t("confirmDelete")} ${label}? ${t("deletionCannotBeUndone")}`)) return;
    setPendingId(id);
    setError("");
    setNotice("");
    const paths = {
      matter: `/matters/${id}`,
      draft: `/drafts/${id}`,
      document: `/documents/${id}`,
      conversation: `/conversations/${id}`,
    };
    try {
      await apiRequest<void>(paths[kind], { method: "DELETE" });
      if (kind === "matter") {
        setMatters((current) => current.filter((item) => item.id !== id));
        setDrafts((current) => current.filter((item) => item.matter_id !== id));
        setDocuments((current) => current.filter((item) => item.matter_id !== id));
        setConversations((current) => current.filter((item) => item.matter_id !== id));
      } else if (kind === "draft") {
        setDrafts((current) => current.filter((item) => item.id !== id));
      } else if (kind === "document") {
        setDocuments((current) => current.filter((item) => item.id !== id));
      } else {
        setConversations((current) => current.filter((item) => item.id !== id));
      }
      setNotice(t("deletionComplete"));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t("saveFailed"));
    } finally {
      setPendingId("");
    }
  }

  async function revokeConsent(consent: Consent) {
    setPendingId(consent.id);
    setError("");
    try {
      const updated = await apiRequest<Consent>(`/consents/${consent.id}/revoke`, { method: "POST" });
      setConsents((current) => current.map((item) => item.id === updated.id ? updated : item));
      setNotice(t("consentRevoked"));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t("saveFailed"));
    } finally {
      setPendingId("");
    }
  }

  return (
    <div className="page page-narrow">
      <p className="eyebrow">{t("demoData")}</p>
      <h1>{t("privacyTitle")}</h1>
      <p className="lead">{t("accessibilityIntro")}</p>
      {authEnabled && profile && (
        <Card>
          <h2>{t("profileTitle")}</h2>
          <p className="muted">{profile.email}</p>
          <form className="form-stack" onSubmit={saveProfile}>
            <label className="form-field">
              <span>{t("fullName")}</span>
              <input maxLength={120} onChange={(event) => setDisplayName(event.target.value)} value={displayName} />
            </label>
            <Button disabled={pendingId === "profile"} type="submit">{t("saveChanges")}</Button>
          </form>
        </Card>
      )}
      <Card>
        <div className="form-stack">
          <div className="form-field">
            <label htmlFor="text-size">{t("textSize")}</label>
            <select
              id="text-size"
              onChange={(event) => setTextSize(event.target.value as TextSize)}
              value={textSize}
            >
              <option value="standard">{t("textSizeStandard")}</option>
              <option value="large">{t("textSizeLarge")}</option>
              <option value="extra-large">{t("textSizeExtraLarge")}</option>
            </select>
          </div>
          <label className="checkbox-field">
            <input
              checked={highContrast}
              onChange={(event) => setHighContrast(event.target.checked)}
              type="checkbox"
            />
            <span>{t("highContrast")}</span>
          </label>
          <label className="checkbox-field">
            <input
              checked={reducedMotion}
              onChange={(event) => setReducedMotion(event.target.checked)}
              type="checkbox"
            />
            <span>{t("reducedMotionSetting")}</span>
          </label>
          <label className="checkbox-field">
            <input
              checked={lowBandwidth}
              onChange={(event) => setLowBandwidth(event.target.checked)}
              type="checkbox"
            />
            <span>{t("lowBandwidthSetting")}</span>
          </label>
        </div>
      </Card>
      <section className="section" aria-labelledby="glossary-heading">
        <h2 id="glossary-heading">{t("glossaryHeading")}</h2>
        <p className="help-text">{t("glossaryReviewNotice")}</p>
        <dl className="glossary-list">
          {terms.map(([term, definition]) => (
            <div className="glossary-entry" key={term}>
              <dt>{term}</dt>
              <dd>{definition}</dd>
            </div>
          ))}
        </dl>
      </section>
      <section className="section" aria-labelledby="saved-data-heading">
        <h2 id="saved-data-heading">{t("savedDataHeading")}</h2>
        <p className="help-text">{t("deletionScopeNotice")}</p>
        {error && <p className="error-message" role="alert">{error}</p>}
        {notice && <p className="success-message" role="status">{notice}</p>}
        {loading && <p role="status">{t("loading")}</p>}
        {!loading && (
          <div className="grid">
            <Card>
              <h3>{t("mattersTitle")}</h3>
              {matters.length ? <ul className="simple-list">{matters.map((matter) => (
                <li key={matter.id}>
                  <span><Link href={`/matters/${matter.id}`}>{matter.title}</Link> · {matter.category}</span>
                  <div className="inline-actions">
                    <Button disabled={pendingId === matter.id} onClick={() => void download(`/matters/${matter.id}/export`, `nyayamitra-matter-${matter.id}.json`)} type="button" variant="secondary">{t("exportData")}</Button>
                    <Button disabled={pendingId === matter.id} onClick={() => void deleteItem("matter", matter.id, matter.title)} type="button" variant="quiet">{t("delete")}</Button>
                  </div>
                </li>
              ))}</ul> : <p className="muted">{t("noMatters")}</p>}
            </Card>
            <Card>
              <h3>{t("savedDrafts")}</h3>
              {drafts.length ? <ul className="simple-list">{drafts.map((draft) => (
                <li key={draft.id}>
                  <span><Link href={`/drafts/${draft.id}`}>{draft.template_type === "rti" ? t("rtiDraft") : t("consumerDraft")}</Link> · v{draft.content_version}</span>
                  <Button disabled={pendingId === draft.id} onClick={() => void deleteItem("draft", draft.id, draft.template_type)} type="button" variant="quiet">{t("delete")}</Button>
                </li>
              ))}</ul> : <p className="muted">{t("noDrafts")}</p>}
            </Card>
            <Card>
              <h3>{t("savedDocumentsHeading")}</h3>
              {documents.length ? <ul className="simple-list">{documents.map((document) => (
                <li key={document.id}>
                  <span>{document.filename} · {document.status}</span>
                  <div className="inline-actions">
                    <Button disabled={pendingId === document.filename} onClick={() => void download(`/documents/${document.id}/content`, document.filename)} type="button" variant="secondary">{t("downloadData")}</Button>
                    <Button disabled={pendingId === document.id} onClick={() => void deleteItem("document", document.id, document.filename)} type="button" variant="quiet">{t("delete")}</Button>
                  </div>
                </li>
              ))}</ul> : <p className="muted">{t("noDocuments")}</p>}
            </Card>
            <Card>
              <h3>{t("chatHistory")}</h3>
              {conversations.length ? <ul className="simple-list">{conversations.map((conversation) => (
                <li key={conversation.id}>
                  <span>{t("conversationLabel")} · {conversation.language.toUpperCase()}</span>
                  <div className="inline-actions">
                    <Link className="text-link" href={`/assistant?conversationId=${conversation.id}`}>{t("continueConversation")}</Link>
                    <Button disabled={pendingId === conversation.id} onClick={() => void deleteItem("conversation", conversation.id, t("conversationLabel"))} type="button" variant="quiet">{t("delete")}</Button>
                  </div>
                </li>
              ))}</ul> : <p className="muted">{t("emptyState")}</p>}
            </Card>
            <Card>
              <h3>{t("consentLog")}</h3>
              {consents.length ? <ul className="simple-list">{consents.map((consent) => (
                <li key={consent.id}>
                  <span>
                    {consent.purpose === "document_upload" ? t("documentUploadConsent") : t("documentProcessingConsent")}
                    {" · "}{t("grantedOn")} {new Date(consent.granted_at).toLocaleDateString(locale)}
                    {" · "}{consent.revoked_at ? t("consentRevokedStatus") : t("consentActive")}
                  </span>
                  {!consent.revoked_at && <Button disabled={pendingId === consent.id} onClick={() => void revokeConsent(consent)} type="button" variant="quiet">{t("revokeConsent")}</Button>}
                </li>
              ))}</ul> : <p className="muted">{t("noConsents")}</p>}
            </Card>
          </div>
        )}
      </section>
    </div>
  );
}
