import { createServerClient } from "@supabase/ssr";
import { NextResponse, type NextRequest } from "next/server";
import { supabaseConfig } from "@/lib/supabase/config";

const publicPaths = ["/", "/login", "/auth/callback"];

/** Refreshes the session on every request and keeps signed-out visitors on the public pages. */
export async function proxy(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  if (!supabaseConfig) return NextResponse.rewrite(new URL("/setup", request.url));

  let response = NextResponse.next({ request });
  const supabase = createServerClient(supabaseConfig.url, supabaseConfig.key, {
    cookies: {
      getAll: () => request.cookies.getAll(),
      setAll(items, headers) {
        for (const { name, value } of items) request.cookies.set(name, value);
        response = NextResponse.next({ request });
        for (const { name, value, options } of items) response.cookies.set(name, value, options);
        for (const [name, value] of Object.entries(headers)) response.headers.set(name, value);
      }
    }
  });
  const { data } = await supabase.auth.getClaims();

  if (data || publicPaths.includes(pathname)) return response;
  if (pathname.startsWith("/api/")) return NextResponse.json({ error: "Sign in first." }, { status: 401 });
  const login = new URL("/login", request.url);
  login.searchParams.set("next", pathname + search);
  return NextResponse.redirect(login);
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico|logo.png).*)"]
};
