"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { ArrowRight, BookOpenText, FileText, HeartHandshake, MessageSquareText, ShieldCheck, Sparkles } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useLanguage } from "@/lib/language";
import { getDemoReply } from "@/lib/adapters/demo";
import { HeroArtwork } from "@/components/features/hero-artwork";

export function HomePage() {
  const { t } = useLanguage();
  const steps = [
    { title: t("describe"), icon: MessageSquareText, copy: t("homeStepOne") },
    { title: t("understand"), icon: BookOpenText, copy: t("homeStepTwo") },
    { title: t("prepare"), icon: FileText, copy: t("homeStepThree") },
    { title: t("getHelp"), icon: HeartHandshake, copy: t("homeStepFour") },
  ];
  return (
    <div className="page">
      <section className="hero">
        <div className="hero-copy">
          <p className="eyebrow">{t("brand")}</p>
          <h1>{t("homeTitle")}</h1>
          <p className="lead">{t("homeIntro")}</p>
          <div className="hero-actions">
            <Link className="button button-primary" href="/assistant">{t("tellStory")} <ArrowRight size={18} aria-hidden="true" /></Link>
            <Link className="button button-secondary" href="/legal-aid">{t("legalAid")}</Link>
          </div>
          <p className="hero-note"><Sparkles size={16} aria-hidden="true" />{t("demoData")}</p>
        </div>
        <HeroArtwork />
      </section>
      <section className="section" aria-labelledby="how-title">
        <div className="section-heading"><p className="eyebrow">{t("howItWorks")}</p><h2 id="how-title">{t("howItWorks")}</h2></div>
        <div className="grid grid-4">
          {steps.map(({ title, icon: Icon, copy }, index) => (
            <Card key={title}>
              <span className="card-icon" aria-hidden="true"><Icon size={20} /></span>
              <p className="eyebrow">0{index + 1}</p><h3>{title}</h3><p className="muted">{copy}</p>
            </Card>
          ))}
        </div>
      </section>
      <section className="section" aria-labelledby="trust-title">
        <div className="section-heading"><p className="eyebrow">{t("trustTitle")}</p><h2 id="trust-title">{t("trustTitle")}</h2></div>
        <div className="trust-strip">
          {[t("officialSources"), t("privateByDesign"), t("notALawFirm")].map((item) => (
            <div className="trust-item" key={item}><ShieldCheck size={20} aria-hidden="true" />{item}</div>
          ))}
        </div>
      </section>
    </div>
  );
}

export function DashboardPage() {
  const { t } = useLanguage();
  const actions = [
    { href: "/assistant", title: t("askQuestion"), icon: MessageSquareText },
    { href: "/intake", title: t("guidedIntake"), icon: BookOpenText },
    { href: "/drafts", title: t("prepareDraft"), icon: FileText },
    { href: "/documents", title: t("uploadDocument"), icon: ShieldCheck },
  ];
  return (
    <div className="page">
      <p className="eyebrow">{t("demoData")}</p><h1>{t("dashboardTitle")}</h1>
      <Disclaimer />
      <section className="section" aria-labelledby="start-title">
        <div className="section-heading"><h2 id="start-title">{t("startSomething")}</h2></div>
        <div className="grid grid-4">
          {actions.map(({ href, title, icon: Icon }) => (
            <Link className="card card-link" href={href} key={href}>
              <span className="card-icon" aria-hidden="true"><Icon size={20} /></span><h3>{title}</h3><span className="text-link">{t("continue")} <ArrowRight size={16} aria-hidden="true" /></span>
            </Link>
          ))}
        </div>
      </section>
      <section className="section" aria-labelledby="matters-title">
        <div className="section-heading"><h2 id="matters-title">{t("sampleMatters")}</h2><p className="muted">{t("emptyState")}</p></div>
        <div className="grid grid-2">
          <Link className="card card-link" href="/matters/demo-consumer"><Badge>{t("demoOnly")}</Badge><h3>{t("consumerExample")}</h3><p className="muted">{t("matterTitle")}</p></Link>
          <Link className="card card-link" href="/matters/demo-rti"><Badge>{t("demoOnly")}</Badge><h3>{t("rtiExample")}</h3><p className="muted">{t("matterTitle")}</p></Link>
        </div>
      </section>
    </div>
  );
}

export function AssistantPage() {
  const { t, locale } = useLanguage();
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [pending, setPending] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!question.trim()) return;
    setPending(true);
    setAnswer("");
    const reply = await getDemoReply(locale);
    setAnswer(reply.answer);
    setPending(false);
  }

  return (
    <div className="page page-narrow">
      <p className="eyebrow">{t("assistant")}</p><h1>{t("chatTitle")}</h1>
      <Disclaimer />
      <div className="chat-panel" aria-live="polite">
        <div className="chat-message"><p>{t("welcomeDemo")}</p></div>
        {question && <div className="chat-message user"><p>{question}</p></div>}
        {pending && <p role="status">{t("preparingDemo")}</p>}
        {answer && <div className="chat-message"><div className="status-line"><Badge>{t("cannotVerify")}</Badge></div><p>{answer}</p><p className="help-text">{t("disclaimer")}</p></div>}
      </div>
      <form className="chat-compose section" onSubmit={submit}>
        <label className="sr-only" htmlFor="question">{t("chatPrompt")}</label>
        <textarea className="chat-input" id="question" onChange={(event) => setQuestion(event.target.value)} placeholder={t("chatPrompt")} value={question} />
        <Button disabled={pending || !question.trim()} type="submit">{t("send")}</Button>
      </form>
      <p className="help-text">{t("disclaimer")}</p>
      <p className="help-text">{t("localOnlyChat")}</p>
    </div>
  );
}

export function IntakePage() {
  const { t } = useLanguage();
  const [submitted, setSubmitted] = useState(false);
  return (
    <div className="page page-narrow">
      <p className="eyebrow">{t("guidedIntake")}</p><h1>{t("intakeTitle")}</h1>
      <Disclaimer />
      {submitted ? (
        <Card role="status">
          <Badge>{t("demoOnly")}</Badge>
          <h2>{t("summaryReady")}</h2>
          <p>{t("summaryNotSaved")}</p>
          <Button onClick={() => setSubmitted(false)} variant="secondary">{t("editAnswers")}</Button>
        </Card>
      ) : (
        <form className="form-stack" onSubmit={(event) => { event.preventDefault(); setSubmitted(true); }}>
          <div className="form-field"><label htmlFor="story">{t("intakePrompt")}</label><textarea id="story" required /></div>
          <div className="form-field"><label htmlFor="category">{t("category")}</label><select defaultValue="consumer" id="category"><option value="consumer">{t("consumer")}</option><option value="rti">{t("rti")}</option></select></div>
          <div className="form-field"><label htmlFor="state">{t("jurisdiction")}</label><input autoComplete="address-level1" id="state" /></div>
          <p className="help-text">{t("sensitiveWarning")}</p>
          <Button type="submit">{t("continue")}</Button>
        </form>
      )}
    </div>
  );
}

export function DraftPage() {
  const { t } = useLanguage();
  const [template, setTemplate] = useState<"rti" | "consumer">("rti");
  const [name, setName] = useState("");
  const [issue, setIssue] = useState("");
  const [showPreview, setShowPreview] = useState(false);
  return (
    <div className="page">
      <p className="eyebrow">{t("prepareDraft")}</p><h1>{t("draftTitle")}</h1>
      <Disclaimer />
      <p className="lead">{t("draftPrompt")}</p>
      <div className="grid grid-2 section">
        <Card>
          <form className="form-stack" onSubmit={(event) => { event.preventDefault(); setShowPreview(true); }}>
            <div className="form-field"><label htmlFor="template">{t("category")}</label><select id="template" onChange={(event) => setTemplate(event.target.value as "rti" | "consumer")} value={template}><option value="rti">{t("rtiDraft")}</option><option value="consumer">{t("consumerDraft")}</option></select></div>
            <div className="form-field"><label htmlFor="name">{t("nameLabel")}</label><input autoComplete="off" id="name" onChange={(event) => setName(event.target.value)} value={name} /></div>
            <div className="form-field"><label htmlFor="issue">{t("issueLabel")}</label><textarea id="issue" onChange={(event) => setIssue(event.target.value)} value={issue} /></div>
            <p className="help-text">{t("localOnlyForm")}</p>
            <Button type="submit">{t("preview")}</Button>
          </form>
        </Card>
        <Card>
          <div className="status-line"><Badge>{t("demoOnly")}</Badge><span className="help-text">{t("reviewBeforeUse")}</span></div>
          {showPreview ? <div aria-live="polite" className="draft-preview section">
            <strong>{template === "rti" ? t("rtiDraft") : t("consumerDraft")}</strong>{"\n\n"}
            {name && `${t("nameLabel")}: ${name}\n`}
            {issue && `${t("issueLabel")}: ${issue}\n`}
            {"\n"}{t("draftNote")}
          </div> : <p className="muted section">{t("emptyState")}</p>}
          <p className="help-text section">{t("disclaimer")}</p>
        </Card>
      </div>
    </div>
  );
}

type GenericPageKind = "auth" | "matters" | "workspace" | "documents" | "legalAid" | "settings" | "about" | "sources" | "disclaimer";

export function GenericPage({ kind }: { kind: GenericPageKind }) {
  const { t, highContrast, setHighContrast } = useLanguage();
  const text: Record<GenericPageKind, { title: string; body: string }> = {
    auth: {
      title: t("signInUnavailable"),
      body: t("guestMode"),
    },
    matters: { title: t("mattersTitle"), body: t("emptyState") },
    workspace: { title: t("workspaceTitle"), body: `${t("matterTitle")} · ${t("demoOnly")}` },
    documents: { title: t("documentsTitle"), body: t("uploadConsent") },
    legalAid: { title: t("legalAidTitle"), body: t("legalAidIntro") },
    settings: { title: t("privacyTitle"), body: t("privacyBody") },
    about: { title: t("aboutTitle"), body: t("aboutBody") },
    sources: { title: t("sourcesTitle"), body: t("sourcesBody") },
    disclaimer: { title: t("disclaimerTitle"), body: t("disclaimerBody") },
  };
  const current = text[kind];
  return (
    <div className="page page-narrow">
      <p className="eyebrow">{t("demoData")}</p><h1>{current.title}</h1>
      <Disclaimer />
      <Card><p>{current.body}</p>
        {kind === "legalAid" && <ul className="info-list">
          <li><strong>{t("nalsa")}</strong><p className="muted">{t("officialPortal")}</p><a href="https://nalsa.gov.in/" rel="noreferrer" target="_blank">nalsa.gov.in ↗</a></li>
          <li><strong>{t("consumerHelpline")}</strong><p className="muted">{t("officialPortal")}</p><a href="https://consumerhelpline.gov.in/" rel="noreferrer" target="_blank">consumerhelpline.gov.in ↗</a></li>
          <li><strong>{t("centralRti")}</strong><p className="muted">{t("officialPortal")}</p><a href="https://rtionline.gov.in/" rel="noreferrer" target="_blank">rtionline.gov.in ↗</a></li>
        </ul>}
        {kind === "auth" && <div className="inline-actions"><Link className="button button-primary" href="/dashboard">{t("dashboardTitle")}</Link></div>}
        {kind === "matters" && <div className="inline-actions"><Link className="button button-secondary" href="/intake">{t("guidedIntake")}</Link><Link className="button button-secondary" href="/matters/demo">{t("matterTitle")}</Link></div>}
        {kind === "workspace" && <div className="inline-actions"><Link className="button button-secondary" href="/assistant">{t("assistant")}</Link><Link className="button button-secondary" href="/drafts">{t("prepareDraft")}</Link></div>}
        {kind === "documents" && <p className="help-text">{t("noUploadControl")}</p>}
        {kind === "settings" && <button aria-pressed={highContrast} className="button button-secondary" onClick={() => setHighContrast(!highContrast)} type="button">{t("highContrast")}</button>}
      </Card>
    </div>
  );
}

function Disclaimer() {
  const { t } = useLanguage();
  return <aside className="disclaimer-banner"><ShieldCheck size={20} aria-hidden="true" /><p>{t("disclaimer")}</p></aside>;
}
