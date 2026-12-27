import { notFound } from "next/navigation";
import type { Project } from "./models";
import { requireUser } from "./supabase/server";

const uuid = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;

/** The project and the signed-in person's place in it. Shows "not found" to anyone who is not a member. */
export async function loadProject(id: string) {
  const { supabase, user } = await requireUser();
  if (!uuid.test(id)) notFound();
  const { data: project, error } = await supabase
    .from("projects")
    .select(
      "id, title, review_question, population, intervention, comparator, outcome, version, project_members(user_id, role, assigned_stages, profiles(full_name, email))"
    )
    .eq("id", id)
    .order("joined_at", { referencedTable: "project_members" })
    .maybeSingle()
    .overrideTypes<Project, { merge: false }>();
  if (error) throw error;
  const me = project?.project_members.find((member) => member.user_id === user.id);
  if (!project || !me) notFound();
  return { supabase, project, me };
}
