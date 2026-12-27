import type { MemberSummary, ReviewProcessStage } from "./models";

/** Owners can open every stage. Everyone else needs the stage assigned to them. */
export function canAccessStage(member: Pick<MemberSummary, "role" | "assignedStages">, stage: ReviewProcessStage) {
  return member.role === "owner" || member.assignedStages.includes(stage);
}
