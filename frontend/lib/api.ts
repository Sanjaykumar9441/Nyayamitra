const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/+$/, "") ??
  "http://127.0.0.1:8000/api/v1";
const DEMO_TOKEN_KEY = "nyayamitra-demo-token";
const SUPABASE_AUTH_MODE = process.env.NEXT_PUBLIC_AUTH_MODE === "supabase";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export interface Matter {
  id: string;
  title: string;
  category: string;
  jurisdiction_state: string | null;
  jurisdiction_district: string | null;
  status: string;
  issue_summary: string | null;
  updated_at: string;
}

export interface Profile {
  id: string;
  email: string | null;
  display_name: string | null;
  preferred_language: "en" | "te";
}

export interface Task {
  id: string;
  matter_id: string;
  title: string;
  due_date: string | null;
  status: "not_started" | "in_progress" | "completed";
  notes: string | null;
  reference_number: string | null;
}

export interface MatterNote {
  id: string;
  content: string;
  created_at: string;
}

export interface Conversation {
  id: string;
  matter_id: string | null;
  language: "en" | "te";
  created_at: string;
}

export interface Consent {
  id: string;
  purpose: string;
  scope: string;
  granted_at: string;
  revoked_at: string | null;
}

export interface ConversationMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  source_metadata: ChatSource[];
}

export interface ChatSource {
  id: string;
  title: string;
  authority: string;
  url: string;
  provision: string | null;
  last_verified_at: string | null;
  freshness_status: "current" | "stale";
}

export interface ChatResponse {
  conversation_id: string;
  answer: string;
  verification_status: "verified" | "needs_verification";
  sources: ChatSource[];
  needs_more_information: boolean;
  follow_up_question: string | null;
  safety_notice: boolean;
  disclaimer: string;
}

export interface DraftField {
  key: string;
  label: string;
  required: boolean;
  help_text: string;
}

export interface DraftTemplate {
  template_type: "rti" | "consumer_grievance";
  title: string;
  description: string;
  fields: DraftField[];
  warnings: string[];
  review_status: "unreviewed";
}

export interface Draft {
  id: string;
  matter_id: string | null;
  template_type: "rti" | "consumer_grievance";
  language: "en" | "te";
  content: string;
  fields: Record<string, string>;
  completeness: { complete: boolean; missing_fields: string[]; warnings: string[] };
  content_version: number;
  review_status: string;
  updated_at: string;
}

export interface Document {
  id: string;
  matter_id: string | null;
  filename: string;
  mime_type: string;
  status: string;
  uploaded_at: string;
}

export interface Evidence {
  id: string;
  description: string;
  event_date: string | null;
  verification_status: string;
}

export interface TimelineEvent {
  id: string;
  title: string;
  description: string;
  event_date: string | null;
}

export interface LegalAidEntry {
  id: string;
  institution_type: string;
  name: string;
  jurisdiction_state: string | null;
  jurisdiction_district: string | null;
  address: string | null;
  phone: string | null;
  official_url: string | null;
  verified_at: string | null;
  source_url: string | null;
}

interface DemoSession {
  access_token: string;
}

async function getDemoToken(): Promise<string> {
  const saved = window.localStorage.getItem(DEMO_TOKEN_KEY);
  if (saved) return saved;

  const response = await fetch(`${API_BASE_URL}/auth/demo`, { method: "POST" });
  if (!response.ok) {
    throw new ApiError("A demo session could not be created.", response.status);
  }
  const session = (await response.json()) as DemoSession;
  window.localStorage.setItem(DEMO_TOKEN_KEY, session.access_token);
  return session.access_token;
}

async function getAccessToken(): Promise<string> {
  if (!SUPABASE_AUTH_MODE) return getDemoToken();
  const { getSupabaseBrowserClient } = await import("@/lib/supabase/client");
  const supabase = getSupabaseBrowserClient();
  if (!supabase) throw new ApiError("Supabase authentication is not configured.", 500);
  const { data, error } = await supabase.auth.getSession();
  if (error) throw new ApiError("Your session could not be refreshed. Sign in again.", 401);
  if (!data.session?.access_token) throw new ApiError("Sign in to continue.", 401);
  return data.session.access_token;
}

function errorMessage(payload: unknown, fallback: string): string {
  if (typeof payload === "object" && payload !== null && "detail" in payload) {
    const detail = payload.detail;
    if (typeof detail === "string") return detail;
    if (typeof detail === "object" && detail !== null && "message" in detail) {
      const message = detail.message;
      if (typeof message === "string") return message;
    }
  }
  return fallback;
}

export async function apiRequest<T>(
  path: string,
  init: RequestInit = {},
  authenticated = true,
): Promise<T> {
  const headers = new Headers(init.headers);
  if (authenticated) {
    headers.set("Authorization", `Bearer ${await getAccessToken()}`);
  }
  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, { ...init, headers });
  } catch {
    throw new Error("The NyayaMitra API is unavailable. Start the local backend and retry.");
  }

  if (!response.ok) {
    let payload: unknown;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    throw new ApiError(errorMessage(payload, "The request could not be completed."), response.status);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export async function apiDownload(path: string, init: RequestInit = {}): Promise<Blob> {
  const token = await getAccessToken();
  const headers = new Headers(init.headers);
  headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${API_BASE_URL}${path}`, { ...init, headers });
  if (!response.ok) {
    let payload: unknown;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    throw new ApiError(errorMessage(payload, "The download could not be prepared."), response.status);
  }
  return response.blob();
}
