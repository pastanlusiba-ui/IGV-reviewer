"use server";

import type { AuthError } from "@supabase/supabase-js";
import { headers } from "next/headers";
import { redirect } from "next/navigation";
import type { ActionResult } from "@/lib/models";
import { safeNext } from "@/lib/safeNext";
import { createClient, requireUser } from "@/lib/supabase/server";

const text = (form: FormData, name: string) => String(form.get(name) ?? "").trim();

function failure(error: AuthError): ActionResult {
  const messages: Record<string, string> = {
    invalid_credentials: "That email and password do not match an account.",
    email_not_confirmed: "Confirm your email first. Open the link we sent you, then sign in.",
    over_email_send_rate_limit: "Too many emails were sent just now. Wait a while, then try again.",
    same_password: "Choose a password you have not used here before."
  };
  // Weak-password messages from Supabase already say what is missing.
  if (error.code === "weak_password") return { ok: false, message: error.message };
  return { ok: false, message: messages[error.code ?? ""] ?? "That did not work. Please try again." };
}

/** Email links come back through /auth/callback. Supabase only accepts addresses on its redirect list. */
async function callbackUrl(next: string) {
  const origin = (await headers()).get("origin") ?? "";
  return `${origin}/auth/callback?next=${encodeURIComponent(next)}`;
}

export async function signIn(form: FormData): Promise<ActionResult> {
  const supabase = await createClient();
  const { error } = await supabase.auth.signInWithPassword({
    email: text(form, "email"),
    password: String(form.get("password") ?? "")
  });
  if (error) return failure(error);
  redirect(safeNext(form.get("next")));
}

export async function signUp(form: FormData): Promise<ActionResult> {
  const supabase = await createClient();
  const { data, error } = await supabase.auth.signUp({
    email: text(form, "email"),
    password: String(form.get("password") ?? ""),
    options: { data: { full_name: text(form, "full_name") }, emailRedirectTo: await callbackUrl("/projects") }
  });
  if (error) return failure(error);
  if (data.session) redirect("/projects");
  return { ok: true, message: "Check your email and open the link to finish creating your account." };
}

export async function requestPasswordReset(form: FormData): Promise<ActionResult> {
  const supabase = await createClient();
  const { error } = await supabase.auth.resetPasswordForEmail(text(form, "email"), {
    redirectTo: await callbackUrl("/reset-password")
  });
  if (error) return failure(error);
  return { ok: true, message: "If that address has an account, a reset link is on its way. Open it in this browser." };
}

export async function setPassword(form: FormData): Promise<ActionResult> {
  const { supabase } = await requireUser();
  const { error } = await supabase.auth.updateUser({ password: String(form.get("password") ?? "") });
  if (error) return failure(error);
  redirect("/projects");
}

export async function signOut() {
  const supabase = await createClient();
  await supabase.auth.signOut({ scope: "local" });
  redirect("/login");
}
