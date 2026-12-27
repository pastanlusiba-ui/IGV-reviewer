import type { Member, ReviewProcessStage } from "./models";

// These only decide what the page shows. The database enforces the same rules (supabase/migrations).

/** Owners can edit every stage, viewers none, everyone else the stages assigned to them. */
export function canEditStage(member: Pick<Member, "role" | "assigned_stages">, stage: ReviewProcessStage) {
  return member.role === "owner" || (member.role !== "viewer" && member.assigned_stages.includes(stage));
}

export function canEditDetails(member: Pick<Member, "role">) {
  return member.role === "owner" || member.role === "editor";
}
