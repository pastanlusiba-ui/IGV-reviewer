import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { supabaseConfig } from "./config";

/** A Supabase client acting as the person who made this request. */
export async function createClient() {
  const store = await cookies();
  if (!supabaseConfig) redirect("/setup");
  return createServerClient(supabaseConfig.url, supabaseConfig.key, {
    cookies: {
      getAll: () => store.getAll(),
      setAll(items) {
        try {
          for (const { name, value, options } of items) store.set(name, value, options);
        } catch {
          // Pages cannot set cookies. proxy.ts has already refreshed the session.
        }
      }
    }
  });
}

/** The client and the signed-in person. Sends everyone else to the sign-in page. */
export async function requireUser() {
  const supabase = await createClient();
  const { data } = await supabase.auth.getUser();
  if (!data.user) redirect("/login");
  return { supabase, user: data.user };
}
