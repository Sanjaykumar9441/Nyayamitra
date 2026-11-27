import { createServerClient } from "@supabase/ssr";
import { NextResponse, type NextRequest } from "next/server";

const protectedPrefixes = [
  "/dashboard",
  "/assistant",
  "/intake",
  "/drafts",
  "/matters",
  "/documents",
  "/workspace",
  "/settings",
];

export async function updateSession(request: NextRequest) {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  const enabled = process.env.NEXT_PUBLIC_AUTH_MODE === "supabase";
  if (!enabled) return NextResponse.next({ request });
  if (!url || !key) {
    return new NextResponse("Supabase auth is enabled but its public URL/key are missing.", {
      status: 500,
    });
  }

  let response = NextResponse.next({ request });
  const supabase = createServerClient(url, key, {
    cookies: {
      getAll: () => request.cookies.getAll(),
      setAll(cookiesToSet) {
        cookiesToSet.forEach(({ name, value }) => request.cookies.set(name, value));
        response = NextResponse.next({ request });
        cookiesToSet.forEach(({ name, value, options }) => response.cookies.set(name, value, options));
      },
    },
  });
  const { data: { user }, error } = await supabase.auth.getUser();
  if (error) {
    const isProtected = protectedPrefixes.some((prefix) =>
      request.nextUrl.pathname === prefix || request.nextUrl.pathname.startsWith(`${prefix}/`)
    );
    if (isProtected) {
      const destination = request.nextUrl.clone();
      destination.pathname = "/auth";
      destination.searchParams.set("next", request.nextUrl.pathname);
      return NextResponse.redirect(destination);
    }
  }

  const isProtected = protectedPrefixes.some((prefix) =>
    request.nextUrl.pathname === prefix || request.nextUrl.pathname.startsWith(`${prefix}/`)
  );
  if (!user && isProtected) {
    const destination = request.nextUrl.clone();
    destination.pathname = "/auth";
    destination.searchParams.set("next", request.nextUrl.pathname);
    return NextResponse.redirect(destination);
  }
  return response;
}
