import { describe, expect, it } from "vitest";
import { reviewStages } from "./demoData";
import { canAccessStage } from "./permissions";

describe("canAccessStage", () => {
  it("lets an owner open every stage, even with none assigned", () => {
    for (const stage of reviewStages) {
      expect(canAccessStage({ role: "owner", assignedStages: [] }, stage.id)).toBe(true);
    }
  });

  it("limits everyone else to their assigned stages", () => {
    for (const role of ["editor", "reviewer", "viewer"] as const) {
      const member = { role, assignedStages: ["screening" as const] };
      expect(canAccessStage(member, "screening")).toBe(true);
      expect(canAccessStage(member, "report")).toBe(false);
    }
  });
});
