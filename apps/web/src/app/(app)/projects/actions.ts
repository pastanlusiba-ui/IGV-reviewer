"use server";

import type { PostgrestError } from "@supabase/supabase-js";
import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import type { ActionResult } from "@/lib/models";
import { requireUser } from "@/lib/supabase/server";

// The database decides who may do each of these. These functions pass the request on and explain a refusal.

const text = (form: FormData, name: string) => String(form.get(name) ?? "").trim();

function failure(error: PostgrestError): ActionResult {
  const messages: Record<string, string> = {
    PT409:
      "Someone else saved a newer version while you were writing, so yours was not saved. Copy your text, reload the page, then add your changes to theirs.",
    "42501": "You do not have permission to do that. Ask the project owner.",
    P0002: "This invitation is no longer available. Ask the project owner to send a new one.",
    "23505": "That person already has an invitation.",
    "23514": "Something in the form is missing or too long. Check it and try again."
  };
  if (!messages[error.code]) console.error("Database error", error.code, error.message);
  return { ok: false, message: messages[error.code] ?? "That was not saved. Please try again." };
}

/** Row-level security hides rows people may not change, so changing none means it was refused. */
const refused: ActionResult = {
  ok: false,
  message: "Nothing was changed. The person may have left already, or you no longer have permission."
};

export async function createProject(form: FormData): Promise<ActionResult> {
  const { supabase } = await requireUser();
  const { data, error } = await supabase.rpc("create_project", {
    p_title: text(form, "title"),
    p_review_question: text(form, "review_question")
  });
  if (error) return failure(error);
  revalidatePath("/projects");
  redirect(`/projects/${data}`);
}

export async function answerInvitation(id: string, accept: boolean): Promise<ActionResult> {
  const { supabase } = await requireUser();
  const { data, error } = await supabase.rpc("answer_invitation", { p_invitation_id: id, p_accept: accept });
  if (error) return failure(error);
  revalidatePath("/projects");
  if (data) redirect(`/projects/${data}`);
  return { ok: true, message: "Invitation declined." };
}

export async function saveDetails(projectId: string, form: FormData): Promise<ActionResult> {
  const { supabase } = await requireUser();
  const { data, error } = await supabase.rpc("save_project_details", {
    p_project_id: projectId,
    p_version: Number(form.get("version")),
    p_title: text(form, "title"),
    p_review_question: text(form, "review_question"),
    p_population: text(form, "population"),
    p_intervention: text(form, "intervention"),
    p_comparator: text(form, "comparator"),
    p_outcome: text(form, "outcome")
  });
  if (error) return failure(error);
  revalidatePath(`/projects/${projectId}`);
  return { ok: true, message: "Saved.", version: data };
}

export async function saveStageNote(projectId: string, stage: string, form: FormData): Promise<ActionResult> {
  const { supabase } = await requireUser();
  const { data, error } = await supabase.rpc("save_stage_note", {
    p_project_id: projectId,
    p_stage: stage,
    p_version: Number(form.get("version")),
    p_body: String(form.get("body") ?? "")
  });
  if (error) return failure(error);
  revalidatePath(`/projects/${projectId}/stages/${stage}`);
  return { ok: true, message: "Saved.", version: data };
}

export async function invite(projectId: string, form: FormData): Promise<ActionResult> {
  const { supabase } = await requireUser();
  const email = text(form, "email").toLowerCase();
  const { data: existing } = await supabase
    .from("project_members")
    .select("user_id, profiles!inner(email)")
    .eq("project_id", projectId)
    .eq("profiles.email", email);
  if (existing?.length) return { ok: false, message: "That person is already on the team." };
  const { error } = await supabase.from("project_invitations").insert({
    project_id: projectId,
    email,
    role: text(form, "role"),
    assigned_stages: form.getAll("stages")
  });
  if (error) return failure(error);
  revalidatePath(`/projects/${projectId}`);
  return {
    ok: true,
    message: `Invitation saved. No email is sent, so ask ${email} to sign in here with that address. It will be waiting on their Projects page.`
  };
}

export async function withdrawInvitation(projectId: string, id: string): Promise<ActionResult> {
  const { supabase } = await requireUser();
  const { error } = await supabase.from("project_invitations").delete().eq("id", id);
  if (error) return failure(error);
  revalidatePath(`/projects/${projectId}`);
  return { ok: true, message: "Invitation withdrawn." };
}

export async function updateMember(projectId: string, userId: string, form: FormData): Promise<ActionResult> {
  const { supabase } = await requireUser();
  const { data, error } = await supabase
    .from("project_members")
    .update({ role: text(form, "role"), assigned_stages: form.getAll("stages") })
    .eq("project_id", projectId)
    .eq("user_id", userId)
    .select("user_id");
  if (error) return failure(error);
  if (!data.length) return refused;
  revalidatePath(`/projects/${projectId}`);
  return { ok: true, message: "Saved." };
}

export async function removeMember(projectId: string, userId: string): Promise<ActionResult> {
  const { supabase, user } = await requireUser();
  const { count, error } = await supabase
    .from("project_members")
    .delete({ count: "exact" })
    .eq("project_id", projectId)
    .eq("user_id", userId);
  if (error) return failure(error);
  if (!count) return refused;
  revalidatePath("/projects", "layout");
  if (userId === user.id) redirect("/projects");
  return { ok: true, message: "Removed from the project." };
}
