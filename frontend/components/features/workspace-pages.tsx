"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  apiDownload,
  apiRequest,
  type ChatResponse,
  type ChatSource,
  type Conversation,
  type ConversationMessage,
  type Document,
  type Draft,
  type DraftTemplate,
  type Evidence,
  type LegalAidEntry,
  type Matter,
  type MatterNote,
  type Task,
  type TimelineEvent,
} from "@/lib/api";
import { useLanguage } from "@/lib/language";
import {
  speechInputSupported,
  speechOutputSupported,
  speakText,
  startSpeechInput,
  stopSpeaking,
} from "@/lib/adapters/speech";

type WorkspaceData = {
  matter: Matter;
  tasks: Task[];
  notes: MatterNote[];
  conversations: Conversation[];
  drafts: Draft[];
  documents: Document[];
  evidence: Evidence[];
  timeline: TimelineEvent[];
};

function ErrorMessage({ children }: { children: string }) {
  return <p className="error-message" role="alert">{children}</p>;
}

function Disclaimer() {
  const { t } = useLanguage();
  return <aside className="disclaimer-banner"><p>{t("disclaimer")}</p></aside>;
}

function dateLabel(value: string, locale: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleDateString(locale);
}

export function ConnectedDashboardPage() {
  const { t, locale } = useLanguage();
  const [matters, setMatters] = useState<Matter[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([
      apiRequest<Matter[]>("/matters"),
      apiRequest<Task[]>("/tasks"),
    ])
      .then(([loadedMatters, loadedTasks]) => {
        if (!active) return;
        setMatters(loadedMatters);
        setTasks(loadedTasks);
        setError("");
      })
      .catch((reason: unknown) => {
        if (active) setError(reason instanceof Error ? reason.message : t("saveFailed"));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [t]);

  return (
    <div className="page">
      <p className="eyebrow">{t("demoData")}</p>
      <h1>{t("dashboardTitle")}</h1>
      <Disclaimer />
      <p className="help-text">{t("localApiNotice")}</p>
      {error && <ErrorMessage>{error}</ErrorMessage>}
      {loading ? <p role="status">{t("loading")}</p> : (
        <section className="section" aria-labelledby="dashboard-matters">
          <div className="section-heading">
            <h2 id="dashboard-matters">{t("mattersTitle")}</h2>
            <Link className="button button-primary" href="/intake">{t("newMatter")}</Link>
          </div>
          {matters.length ? (
            <div className="grid grid-2">
              {matters.map((matter) => (
                <Link className="card card-link" href={`/matters/${matter.id}`} key={matter.id}>
                  <Badge>{matter.status}</Badge>
                  <h3>{matter.title}</h3>
                  <p className="muted">{matter.category} · {dateLabel(matter.updated_at, locale)}</p>
                </Link>
              ))}
            </div>
          ) : <p className="muted">{t("noMatters")}</p>}
        </section>
      )}
      {!loading && (
        <section className="section" aria-labelledby="dashboard-tasks">
          <h2 id="dashboard-tasks">{t("createTask")}</h2>
          {tasks.length ? (
            <ul className="simple-list">
              {tasks.slice(0, 8).map((task) => (
                <li key={task.id}>
                  <Link href={`/matters/${task.matter_id}`}>{task.title}</Link>
                  <Badge>{t(task.status === "completed" ? "statusCompleted" : task.status === "in_progress" ? "statusInProgress" : "statusNotStarted")}</Badge>
                </li>
              ))}
            </ul>
          ) : <p className="muted">{t("noTasks")}</p>}
        </section>
      )}
    </div>
  );
}

export function ConnectedMattersPage() {
  const { t } = useLanguage();
  const [matters, setMatters] = useState<Matter[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    apiRequest<Matter[]>("/matters")
      .then((value) => { if (active) setMatters(value); })
      .catch((reason: unknown) => {
        if (active) setError(reason instanceof Error ? reason.message : t("saveFailed"));
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [t]);

  return (
    <div className="page">
      <p className="eyebrow">{t("demoData")}</p>
      <h1>{t("mattersTitle")}</h1>
      <Disclaimer />
      <p className="help-text">{t("localApiNotice")}</p>
      <div className="inline-actions"><Link className="button button-primary" href="/intake">{t("newMatter")}</Link></div>
      {error && <ErrorMessage>{error}</ErrorMessage>}
      {loading ? <p role="status">{t("loading")}</p> : matters.length ? (
        <div className="grid grid-2 section">
          {matters.map((matter) => (
            <Link className="card card-link" href={`/matters/${matter.id}`} key={matter.id}>
              <Badge>{matter.status}</Badge>
              <h2>{matter.title}</h2>
              <p>{matter.category}</p>
              {matter.jurisdiction_state && <p className="muted">{matter.jurisdiction_district ? `${matter.jurisdiction_district}, ` : ""}{matter.jurisdiction_state}</p>}
            </Link>
          ))}
        </div>
      ) : <p className="muted section">{t("noMatters")}</p>}
    </div>
  );
}

export function ConnectedIntakePage() {
  const { t } = useLanguage();
  const [story, setStory] = useState("");
  const [category, setCategory] = useState("consumer");
  const [state, setState] = useState("");
  const [district, setDistrict] = useState("");
  const [consent, setConsent] = useState(false);
  const [created, setCreated] = useState<Matter | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!consent || !story.trim()) return;
    setPending(true);
    setError("");
    try {
      const matter = await apiRequest<Matter>("/matters", {
        method: "POST",
        body: JSON.stringify({
          title: story.trim().replace(/\s+/g, " ").slice(0, 150),
          category,
          jurisdiction_state: state.trim() || null,
          jurisdiction_district: district.trim() || null,
          issue_summary: story.trim(),
        }),
      });
      setCreated(matter);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t("saveFailed"));
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="page page-narrow">
      <p className="eyebrow">{t("guidedIntake")}</p>
      <h1>{t("intakeTitle")}</h1>
      <Disclaimer />
      <p className="help-text">{t("localApiNotice")}</p>
      {created ? (
        <Card role="status">
          <h2>{t("summaryReady")}</h2>
          <p>{created.title}</p>
          <Link className="button button-primary" href={`/matters/${created.id}`}>{t("openWorkspace")}</Link>
        </Card>
      ) : (
        <form className="form-stack" onSubmit={submit}>
          <div className="form-field">
            <label htmlFor="story">{t("intakePrompt")}</label>
            <textarea id="story" onChange={(event) => setStory(event.target.value)} required value={story} />
          </div>
          <div className="form-field">
            <label htmlFor="category">{t("matterCategory")}</label>
            <select id="category" onChange={(event) => setCategory(event.target.value)} value={category}>
              <option value="consumer">{t("consumer")}</option>
              <option value="rti">{t("rti")}</option>
            </select>
          </div>
          <div className="form-field">
            <label htmlFor="state">{t("jurisdiction")}</label>
            <input id="state" onChange={(event) => setState(event.target.value)} value={state} />
          </div>
          <div className="form-field">
            <label htmlFor="district">{t("jurisdictionDistrict")}</label>
            <input id="district" onChange={(event) => setDistrict(event.target.value)} value={district} />
          </div>
          <label className="checkbox-field">
            <input checked={consent} onChange={(event) => setConsent(event.target.checked)} required type="checkbox" />
            <span>{t("saveMatterConsent")}</span>
          </label>
          <p className="help-text">{t("sensitiveWarning")}</p>
          {error && <ErrorMessage>{error}</ErrorMessage>}
          <Button disabled={pending || !consent} type="submit">{pending ? t("loading") : t("createMatter")}</Button>
        </form>
      )}
    </div>
  );
}

type DisplayMessage = {
  role: "user" | "assistant";
  content: string;
  sources?: ChatSource[];
  verification?: ChatResponse["verification_status"];
};

export function ConnectedAssistantPage() {
  const { t, locale } = useLanguage();
  const [matterId, setMatterId] = useState("");
  const [conversationId, setConversationId] = useState("");
  const [messages, setMessages] = useState<DisplayMessage[]>([]);
  const [question, setQuestion] = useState("");
  const [saveConversation, setSaveConversation] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [speechInputAvailable, setSpeechInputAvailable] = useState(false);
  const [speechOutputAvailable, setSpeechOutputAvailable] = useState(false);
  const [speechConsent, setSpeechConsent] = useState(false);
  const [listening, setListening] = useState(false);
  const [speechNotice, setSpeechNotice] = useState("");
  const speechStopRef = useRef<(() => void) | null>(null);

  useEffect(() => {
    setSpeechInputAvailable(speechInputSupported());
    setSpeechOutputAvailable(speechOutputSupported());
    return () => {
      speechStopRef.current?.();
      stopSpeaking();
    };
  }, []);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const selectedMatter = params.get("matterId") ?? "";
    const selectedConversation = params.get("conversationId") ?? "";
    setMatterId(selectedMatter);
    if (!selectedConversation) return;
    setConversationId(selectedConversation);
    setSaveConversation(true);
    let active = true;
    apiRequest<ConversationMessage[]>(`/conversations/${selectedConversation}/messages`)
      .then((loaded) => {
        if (active) setMessages(loaded.map((message) => ({
          role: message.role,
          content: message.content,
          sources: message.source_metadata,
        })));
      })
      .catch((reason: unknown) => {
        if (active) setError(reason instanceof Error ? reason.message : t("saveFailed"));
      });
    return () => { active = false; };
  }, [t]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || pending) return;
    setPending(true);
    setError("");
    setMessages((current) => [...current, { role: "user", content: trimmed }]);
    setQuestion("");
    try {
      const response = await apiRequest<ChatResponse>("/chat", {
        method: "POST",
        body: JSON.stringify({
          question: trimmed,
          language: locale,
          matter_id: matterId || null,
          conversation_id: conversationId || null,
          save_conversation: saveConversation,
        }),
      });
      setMessages((current) => [...current, {
        role: "assistant",
        content: response.answer,
        sources: response.sources,
        verification: response.verification_status,
      }]);
      if (saveConversation || conversationId) setConversationId(response.conversation_id);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t("saveFailed"));
    } finally {
      setPending(false);
    }
  }

  function startVoiceInput() {
    if (!speechConsent || !speechInputAvailable) return;
    setSpeechNotice("");
    const stop = startSpeechInput(
      locale,
      (transcript) => setQuestion((current) => `${current}${current ? " " : ""}${transcript}`),
      () => {
        setSpeechNotice(t("speechInputError"));
        setListening(false);
        speechStopRef.current = null;
      },
      () => {
        setListening(false);
        speechStopRef.current = null;
      },
    );
    if (!stop) {
      setSpeechNotice(t("speechInputError"));
      return;
    }
    speechStopRef.current = stop;
    setListening(true);
    setSpeechNotice(t("speechListening"));
  }

  function stopVoiceInput() {
    speechStopRef.current?.();
    speechStopRef.current = null;
    setListening(false);
    setSpeechNotice(t("speechStopped"));
  }

  return (
    <div className="page page-narrow">
      <p className="eyebrow">{t("assistant")}</p>
      <h1>{t("chatTitle")}</h1>
      <Disclaimer />
      <p className="help-text">{t("localApiNotice")}</p>
      {matterId && <p className="help-text">{t("matter")}: <Link href={`/matters/${matterId}`}>{t("workspaceTitle")}</Link></p>}
      <div aria-live="polite" aria-relevant="additions text" className="chat-panel">
        {!messages.length && <div className="chat-message"><p>{t("welcomeDemo")}</p></div>}
        {messages.map((message, index) => (
          <div className={message.role === "user" ? "chat-message user" : "chat-message"} key={`${index}-${message.role}`}>
            {message.role === "assistant" && <div className="status-line"><Badge>{message.verification === "verified" ? t("current") : t("cannotVerify")}</Badge></div>}
            <p>{message.content}</p>
            {message.role === "assistant" && speechOutputAvailable && (
              <Button
                onClick={() => {
                  if (!speakText(message.content, locale)) setSpeechNotice(t("speechOutputUnsupported"));
                  else setSpeechNotice("");
                }}
                type="button"
                variant="quiet"
              >
                {t("speakAnswer")}
              </Button>
            )}
            {message.sources?.map((source) => <SourceCard key={`${index}-${source.id}`} source={source} />)}
            {message.role === "assistant" && <p className="help-text">{t("disclaimer")}</p>}
          </div>
        ))}
        {pending && <p role="status">{t("preparingDemo")}</p>}
      </div>
      <fieldset className="speech-controls section">
        <legend>{t("voiceSection")}</legend>
        <label className="checkbox-field">
          <input
            checked={speechConsent}
            onChange={(event) => setSpeechConsent(event.target.checked)}
            type="checkbox"
          />
          <span>{t("speechInputConsent")}</span>
        </label>
        <div className="inline-actions">
          <Button disabled={!speechConsent || !speechInputAvailable || listening} onClick={startVoiceInput} type="button">
            {t("speechInputStart")}
          </Button>
          {listening && <Button onClick={stopVoiceInput} type="button" variant="secondary">{t("speechInputStop")}</Button>}
        </div>
        {!speechInputAvailable && <p className="help-text">{t("speechInputUnsupported")}</p>}
        {!speechOutputAvailable && <p className="help-text">{t("speechOutputUnsupported")}</p>}
        {speechNotice && <p aria-live="polite" className="help-text" role="status">{speechNotice}</p>}
      </fieldset>
      <form className="chat-compose section" onSubmit={submit}>
        <label className="sr-only" htmlFor="question">{t("chatPrompt")}</label>
        <textarea className="chat-input" id="question" onChange={(event) => setQuestion(event.target.value)} placeholder={t("chatPrompt")} value={question} />
        <label className="checkbox-field compact">
          <input checked={saveConversation || Boolean(conversationId)} disabled={Boolean(conversationId)} onChange={(event) => setSaveConversation(event.target.checked)} type="checkbox" />
          <span>{t("saveConsent")}</span>
        </label>
        <Button disabled={pending || !question.trim()} type="submit">{t("send")}</Button>
      </form>
      {error && <ErrorMessage>{error}</ErrorMessage>}
      <p className="help-text">{t("localOnlyChat")}</p>
    </div>
  );
}

function SourceCard({ source }: { source: ChatSource }) {
  const { t, locale } = useLanguage();
  return (
    <div className="source-card">
      <strong>{source.title}</strong>
      <p className="muted">{source.authority}{source.provision ? ` · ${source.provision}` : ""}</p>
      {source.last_verified_at && <p className="help-text">{t("verifiedOn")}: {dateLabel(source.last_verified_at, locale)}</p>}
      <a href={source.url} rel="noreferrer" target="_blank">{t("source")}: {source.url}</a>
    </div>
  );
}

export function ConnectedMatterWorkspacePage({ matterId }: { matterId: string }) {
  const { t, locale } = useLanguage();
  const [workspace, setWorkspace] = useState<WorkspaceData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [taskTitle, setTaskTitle] = useState("");
  const [noteContent, setNoteContent] = useState("");
  const [pending, setPending] = useState(false);

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [matter, tasks, notes, conversations, drafts, documents, evidence, timeline] = await Promise.all([
        apiRequest<Matter>(`/matters/${matterId}`),
        apiRequest<Task[]>(`/tasks?matter_id=${matterId}`),
        apiRequest<MatterNote[]>(`/matters/${matterId}/notes`),
        apiRequest<Conversation[]>(`/conversations?matter_id=${matterId}`),
        apiRequest<Draft[]>(`/drafts?matter_id=${matterId}`),
        apiRequest<Document[]>(`/documents?matter_id=${matterId}`),
        apiRequest<Evidence[]>(`/matters/${matterId}/evidence`),
        apiRequest<TimelineEvent[]>(`/matters/${matterId}/timeline`),
      ]);
      setWorkspace({ matter, tasks, notes, conversations, drafts, documents, evidence, timeline });
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t("saveFailed"));
    } finally {
      setLoading(false);
    }
  }, [matterId, t]);

  useEffect(() => { void loadWorkspace(); }, [loadWorkspace]);

  async function addTask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!workspace || !taskTitle.trim()) return;
    setPending(true);
    setError("");
    try {
      const task = await apiRequest<Task>("/tasks", {
        method: "POST",
        body: JSON.stringify({ matter_id: workspace.matter.id, title: taskTitle.trim() }),
      });
      setWorkspace({ ...workspace, tasks: [...workspace.tasks, task] });
      setTaskTitle("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t("saveFailed"));
    } finally {
      setPending(false);
    }
  }

  async function addNote(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!workspace || !noteContent.trim()) return;
    setPending(true);
    setError("");
    try {
      const note = await apiRequest<MatterNote>(`/matters/${workspace.matter.id}/notes`, {
        method: "POST",
        body: JSON.stringify({ content: noteContent.trim() }),
      });
      setWorkspace({ ...workspace, notes: [note, ...workspace.notes] });
      setNoteContent("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t("saveFailed"));
    } finally {
      setPending(false);
    }
  }

  async function saveTask(task: Task, form: HTMLFormElement) {
    const formData = new FormData(form);
    setPending(true);
    setError("");
    try {
      const updated = await apiRequest<Task>(`/tasks/${task.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          status: formData.get("status"),
          notes: formData.get("notes") || null,
          reference_number: formData.get("reference_number") || null,
        }),
      });
      setWorkspace((current) => current ? {
        ...current,
        tasks: current.tasks.map((item) => item.id === task.id ? updated : item),
      } : current);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t("saveFailed"));
    } finally {
      setPending(false);
    }
  }

  async function deleteNote(noteId: string) {
    if (!workspace) return;
    setPending(true);
    setError("");
    try {
      await apiRequest<void>(`/matters/${workspace.matter.id}/notes/${noteId}`, { method: "DELETE" });
      setWorkspace({ ...workspace, notes: workspace.notes.filter((note) => note.id !== noteId) });
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t("saveFailed"));
    } finally {
      setPending(false);
    }
  }

  async function exportWorkspace() {
    if (!workspace) return;
    setPending(true);
    setError("");
    try {
      const blob = await apiDownload(`/matters/${workspace.matter.id}/export`);
      const url = window.URL.createObjectURL(blob);
      const link = window.document.createElement("a");
      link.href = url;
      link.download = `nyayamitra-matter-${workspace.matter.id}.json`;
      link.click();
      window.URL.revokeObjectURL(url);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t("saveFailed"));
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="page">
      <p className="eyebrow">{t("workspaceTitle")}</p>
      <h1>{workspace?.matter.title ?? t("workspaceTitle")}</h1>
      {loading && <p role="status">{t("loading")}</p>}
      {error && <ErrorMessage>{error}</ErrorMessage>}
      {workspace && (
        <>
          <Disclaimer />
          <p className="help-text">{workspace.matter.category} · {workspace.matter.status}
            {workspace.matter.jurisdiction_state ? ` · ${workspace.matter.jurisdiction_state}` : ""}
          </p>
          <p>{workspace.matter.issue_summary}</p>
          <div className="inline-actions">
            <Link className="button button-primary" href={`/assistant?matterId=${workspace.matter.id}`}>{t("assistant")}</Link>
            <Link className="button button-secondary" href={`/drafts?matterId=${workspace.matter.id}`}>{t("createDraft")}</Link>
            <Link className="button button-secondary" href="/legal-aid">{t("legalAid")}</Link>
            <Button disabled={pending} onClick={() => void exportWorkspace()} type="button">{t("exportMatter")}</Button>
          </div>

          <section className="section" aria-labelledby="tasks-heading">
            <h2 id="tasks-heading">{t("createTask")}</h2>
            <form className="inline-form" onSubmit={addTask}>
              <label className="sr-only" htmlFor="task-title">{t("taskTitle")}</label>
              <input id="task-title" maxLength={240} onChange={(event) => setTaskTitle(event.target.value)} required value={taskTitle} />
              <Button disabled={pending || !taskTitle.trim()} type="submit">{t("createTask")}</Button>
            </form>
            {workspace.tasks.length ? <div className="grid section">
              {workspace.tasks.map((task) => (
                <form className="card task-card" key={task.id} onSubmit={(event) => { event.preventDefault(); void saveTask(task, event.currentTarget); }}>
                  <h3>{task.title}</h3>
                  <div className="form-field">
                    <label htmlFor={`task-status-${task.id}`}>{t("taskStatus")}</label>
                    <select defaultValue={task.status} id={`task-status-${task.id}`} name="status">
                      <option value="not_started">{t("statusNotStarted")}</option>
                      <option value="in_progress">{t("statusInProgress")}</option>
                      <option value="completed">{t("statusCompleted")}</option>
                    </select>
                  </div>
                  <div className="form-field">
                    <label htmlFor={`task-notes-${task.id}`}>{t("notes")}</label>
                    <textarea defaultValue={task.notes ?? ""} id={`task-notes-${task.id}`} name="notes" />
                  </div>
                  <div className="form-field">
                    <label htmlFor={`task-reference-${task.id}`}>{t("referenceNumber")}</label>
                    <input defaultValue={task.reference_number ?? ""} id={`task-reference-${task.id}`} name="reference_number" />
                  </div>
                  <Button disabled={pending} type="submit">{t("saveTask")}</Button>
                </form>
              ))}
            </div> : <p className="muted">{t("noTasks")}</p>}
          </section>

          <section className="section" aria-labelledby="notes-heading">
            <h2 id="notes-heading">{t("addNote")}</h2>
            <form className="form-stack" onSubmit={addNote}>
              <div className="form-field">
                <label htmlFor="matter-note">{t("noteContent")}</label>
                <textarea id="matter-note" maxLength={5000} onChange={(event) => setNoteContent(event.target.value)} required value={noteContent} />
              </div>
              <Button disabled={pending || !noteContent.trim()} type="submit">{t("createNote")}</Button>
            </form>
            {workspace.notes.length ? <ul className="simple-list section">
              {workspace.notes.map((note) => (
                <li key={note.id}>
                  <span>{note.content}</span>
                  <button className="text-button" disabled={pending} onClick={() => void deleteNote(note.id)} type="button">{t("delete")}</button>
                </li>
              ))}
            </ul> : <p className="muted section">{t("noNotes")}</p>}
          </section>

          <section className="section" aria-labelledby="conversations-heading">
            <h2 id="conversations-heading">{t("savedConversations")}</h2>
            {workspace.conversations.length ? <ul className="simple-list">
              {workspace.conversations.map((conversation) => (
                <li key={conversation.id}>
                  <span>{dateLabel(conversation.created_at, locale)} · {conversation.language.toUpperCase()}</span>
                  <Link className="text-link" href={`/assistant?matterId=${workspace.matter.id}&conversationId=${conversation.id}`}>{t("continueConversation")}</Link>
                </li>
              ))}
            </ul> : <p className="muted">{t("noSavedConversations")}</p>}
          </section>

          <section className="section" aria-labelledby="drafts-heading">
            <h2 id="drafts-heading">{t("savedDrafts")}</h2>
            {workspace.drafts.length ? <ul className="simple-list">
              {workspace.drafts.map((draft) => (
                <li key={draft.id}>
                  <span>{draft.template_type === "rti" ? t("rtiDraft") : t("consumerDraft")} · v{draft.content_version}</span>
                  <Link className="text-link" href={`/drafts/${draft.id}`}>{t("openDraft")}</Link>
                </li>
              ))}
            </ul> : <p className="muted">{t("noDrafts")}</p>}
          </section>

          <section className="section" aria-labelledby="documents-heading">
            <h2 id="documents-heading">{t("savedDocuments")}</h2>
            {workspace.documents.length ? <ul className="simple-list">
              {workspace.documents.map((document) => <li key={document.id}>{document.filename} · {document.status}</li>)}
            </ul> : <p className="muted">{t("noDocuments")}</p>}
          </section>

          <div className="grid grid-2 section">
            <section aria-labelledby="evidence-heading">
              <h2 id="evidence-heading">{t("evidence")}</h2>
              {workspace.evidence.length ? <ul className="simple-list">
                {workspace.evidence.map((item) => <li key={item.id}>{item.description} · {item.verification_status}</li>)}
              </ul> : <p className="muted">{t("noEvidence")}</p>}
            </section>
            <section aria-labelledby="timeline-heading">
              <h2 id="timeline-heading">{t("timeline")}</h2>
              {workspace.timeline.length ? <ul className="simple-list">
                {workspace.timeline.map((item) => <li key={item.id}>{item.event_date ?? ""} {item.title}: {item.description}</li>)}
              </ul> : <p className="muted">{t("noTimeline")}</p>}
            </section>
          </div>
        </>
      )}
    </div>
  );
}

export function ConnectedDraftPage({ draftId }: { draftId?: string }) {
  const { t, locale } = useLanguage();
  const [templates, setTemplates] = useState<DraftTemplate[]>([]);
  const [drafts, setDrafts] = useState<Draft[]>([]);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [templateType, setTemplateType] = useState<DraftTemplate["template_type"]>("rti");
  const [matterId, setMatterId] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    setMatterId(params.get("matterId") ?? "");
    let active = true;
    const load = async () => {
      try {
        const [loadedTemplates, loadedDrafts] = await Promise.all([
          apiRequest<DraftTemplate[]>(`/draft-templates?language=${locale}`),
          apiRequest<Draft[]>(`/drafts${params.get("matterId") ? `?matter_id=${params.get("matterId")}` : ""}`),
        ]);
        if (!active) return;
        setTemplates(loadedTemplates);
        setDrafts(loadedDrafts);
        if (draftId) {
          const loadedDraft = await apiRequest<Draft>(`/drafts/${draftId}`);
          if (!active) return;
          setDraft(loadedDraft);
          setTemplateType(loadedDraft.template_type);
          setFields(loadedDraft.fields);
        }
      } catch (reason) {
        if (active) setError(reason instanceof Error ? reason.message : t("saveFailed"));
      } finally {
        if (active) setLoading(false);
      }
    };
    void load();
    return () => { active = false; };
  }, [draftId, locale, t]);

  const selectedTemplate = templates.find((template) => template.template_type === templateType);

  async function saveDraft(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPending(true);
    setError("");
    setNotice("");
    try {
      const saved = await apiRequest<Draft>(
        draft ? `/drafts/${draft.id}` : "/drafts",
        {
          method: draft ? "PUT" : "POST",
          body: JSON.stringify(draft
            ? { language: locale, fields }
            : {
                template_type: templateType,
                language: locale,
                matter_id: matterId || null,
                fields,
              }),
        },
      );
      setDraft(saved);
      setDrafts((current) => [saved, ...current.filter((item) => item.id !== saved.id)]);
      setTemplateType(saved.template_type);
      setFields(saved.fields);
      setNotice(t("draftSaved"));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t("saveFailed"));
    } finally {
      setPending(false);
    }
  }

  async function download(format: "pdf" | "docx") {
    if (!draft || !draft.completeness.complete) return;
    setPending(true);
    setError("");
    try {
      const blob = await apiDownload(`/drafts/${draft.id}/export`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ format }),
      });
      const url = window.URL.createObjectURL(blob);
      const link = window.document.createElement("a");
      link.href = url;
      link.download = `nyayamitra-draft-${draft.id}.${format}`;
      link.click();
      window.URL.revokeObjectURL(url);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t("saveFailed"));
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="page">
      <p className="eyebrow">{t("prepareDraft")}</p>
      <h1>{t("draftTitle")}</h1>
      <Disclaimer />
      <p className="help-text">{t("localApiNotice")}</p>
      <p className="help-text">{t("templatesUnreviewed")}</p>
      {loading && <p role="status">{t("loading")}</p>}
      {error && <ErrorMessage>{error}</ErrorMessage>}
      {notice && <p role="status">{notice}</p>}
      {!draftId && drafts.length > 0 && (
        <section className="section" aria-labelledby="draft-list-heading">
          <h2 id="draft-list-heading">{t("draftList")}</h2>
          <ul className="simple-list">
            {drafts.map((item) => (
              <li key={item.id}>
                <span>{item.template_type === "rti" ? t("rtiDraft") : t("consumerDraft")} · v{item.content_version}</span>
                <Link className="text-link" href={`/drafts/${item.id}`}>{t("openDraft")}</Link>
              </li>
            ))}
          </ul>
        </section>
      )}
      {!loading && (
        <div className="grid grid-2 section">
          <Card>
            <form className="form-stack" onSubmit={saveDraft}>
              {!draft && <div className="form-field">
                <label htmlFor="template-type">{t("category")}</label>
                <select id="template-type" onChange={(event) => {
                  setTemplateType(event.target.value as DraftTemplate["template_type"]);
                  setFields({});
                }} value={templateType}>
                  {templates.map((template) => <option key={template.template_type} value={template.template_type}>{template.title}</option>)}
                </select>
              </div>}
              {selectedTemplate?.description && <p className="muted">{selectedTemplate.description}</p>}
              {selectedTemplate?.fields.map((field) => (
                <div className="form-field" key={field.key}>
                  <label htmlFor={`draft-${field.key}`}>{field.label}{field.required ? " *" : ""}</label>
                  <textarea
                    id={`draft-${field.key}`}
                    maxLength={5000}
                    onChange={(event) => setFields((current) => ({ ...current, [field.key]: event.target.value }))}
                    required={field.required}
                    value={fields[field.key] ?? ""}
                  />
                  <span className="help-text">{field.help_text}</span>
                </div>
              ))}
              <Button disabled={pending || !templates.length} type="submit">{pending ? t("loading") : t("saveDraft")}</Button>
            </form>
          </Card>
          <Card>
            <div className="status-line"><Badge>{draft?.review_status ?? "unreviewed"}</Badge><span className="help-text">{t("reviewBeforeUse")}</span></div>
            {draft ? (
              <>
                <p className="section">{t("draftCompleteness")}: {draft.completeness.complete ? t("draftComplete") : t("draftIncomplete")}</p>
                {draft.completeness.missing_fields.length > 0 && <p className="help-text">{t("missingFields")}: {draft.completeness.missing_fields.join(", ")}</p>}
                <pre className="draft-preview">{draft.content}</pre>
                <div className="inline-actions">
                  <Button disabled={pending || !draft.completeness.complete} onClick={() => void download("pdf")} type="button">{t("exportPdf")}</Button>
                  <Button disabled={pending || !draft.completeness.complete} onClick={() => void download("docx")} variant="secondary" type="button">{t("exportDocx")}</Button>
                </div>
              </>
            ) : <p className="muted section">{t("emptyState")}</p>}
            <p className="help-text section">{t("disclaimer")}</p>
          </Card>
        </div>
      )}
    </div>
  );
}

export function ConnectedLegalAidPage() {
  const { t } = useLanguage();
  const [state, setState] = useState("");
  const [district, setDistrict] = useState("");
  const [search, setSearch] = useState("");
  const [entries, setEntries] = useState<LegalAidEntry[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const searchDirectory = useCallback(async (event?: FormEvent<HTMLFormElement>) => {
    event?.preventDefault();
    setLoading(true);
    setError("");
    const params = new URLSearchParams();
    if (state.trim()) params.set("state", state.trim());
    if (district.trim()) params.set("district", district.trim());
    if (search.trim()) params.set("search", search.trim());
    try {
      const query = params.toString();
      const result = await apiRequest<LegalAidEntry[]>(`/legal-aid${query ? `?${query}` : ""}`, {}, false);
      setEntries(result);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : t("saveFailed"));
    } finally {
      setLoading(false);
    }
  }, [district, search, state, t]);

  useEffect(() => { void searchDirectory(); }, [searchDirectory]);

  return (
    <div className="page page-narrow">
      <p className="eyebrow">{t("legalAid")}</p>
      <h1>{t("legalAidTitle")}</h1>
      <Disclaimer />
      <p>{t("legalAidIntro")}</p>
      <p className="help-text">{t("officialDataNotice")}</p>
      <form className="form-stack" onSubmit={(event) => void searchDirectory(event)}>
        <div className="form-field"><label htmlFor="directory-state">{t("state")}</label><input id="directory-state" onChange={(event) => setState(event.target.value)} value={state} /></div>
        <div className="form-field"><label htmlFor="directory-district">{t("district")}</label><input id="directory-district" onChange={(event) => setDistrict(event.target.value)} value={district} /></div>
        <div className="form-field"><label htmlFor="directory-search">{t("directorySearch")}</label><input id="directory-search" onChange={(event) => setSearch(event.target.value)} value={search} /></div>
        <Button disabled={loading} type="submit">{loading ? t("loading") : t("applyFilters")}</Button>
      </form>
      {error && <ErrorMessage>{error}</ErrorMessage>}
      {entries.length ? <ul className="info-list section">
        {entries.map((entry) => (
          <li key={entry.id}>
            <strong>{entry.name}</strong>
            <p>{entry.institution_type}{entry.jurisdiction_state ? ` · ${entry.jurisdiction_state}` : ""}{entry.jurisdiction_district ? ` · ${entry.jurisdiction_district}` : ""}</p>
            {entry.address && <p>{entry.address}</p>}
            {entry.phone && <p>{entry.phone}</p>}
            {entry.verified_at && <p className="help-text">{t("verifiedOn")}: {entry.verified_at}</p>}
            {entry.source_url && <a href={entry.source_url} rel="noreferrer" target="_blank">{t("source")}</a>}
            {entry.official_url && <a href={entry.official_url} rel="noreferrer" target="_blank">{t("officialPortal")}</a>}
          </li>
        ))}
      </ul> : !loading && <p className="muted section">{t("noVerifiedEntries")}</p>}
      <section className="section" aria-labelledby="portal-heading">
        <h2 id="portal-heading">{t("legalAidPortals")}</h2>
        <ul className="info-list">
          <li><strong>{t("nalsa")}</strong><p className="muted">{t("officialPortal")}</p><a href="https://nalsa.gov.in/" rel="noreferrer" target="_blank">nalsa.gov.in ↗</a></li>
          <li><strong>{t("consumerHelpline")}</strong><p className="muted">{t("officialPortal")}</p><a href="https://consumerhelpline.gov.in/" rel="noreferrer" target="_blank">consumerhelpline.gov.in ↗</a></li>
          <li><strong>{t("centralRti")}</strong><p className="muted">{t("officialPortal")}</p><a href="https://rtionline.gov.in/" rel="noreferrer" target="_blank">rtionline.gov.in ↗</a></li>
        </ul>
      </section>
    </div>
  );
}
