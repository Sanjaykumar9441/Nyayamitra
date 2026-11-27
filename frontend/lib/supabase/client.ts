"use client";

import { createBrowserClient } from "@supabase/ssr";
import type { SupabaseClient } from "@supabase/supabase-js";

let client: SupabaseClient | null = null;

export function isSupabaseAuthEnabled(): boolean {
  return process.env.NEXT_PUBLIC_AUTH_MODE === "supabase";
}

export function getSupabaseBrowserClient(): SupabaseClient | null {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  if (!isSupabaseAuthEnabled() || !url || !key) return null;
  client ??= createBrowserClient(url, key);
  return client;
}
