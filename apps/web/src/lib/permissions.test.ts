import { describe, expect, it } from "vitest";
import { canEditStage } from "./permissions";
import { reviewStages } from "./stages";

describe("canEditStage", () => {
  it("lets an owner edit every stage, even with none assigned", () => {
    for (const stage of reviewStages) {
      expect(canEditStage({ role: "owner", assigned_stages: [] }, stage.id)).toBe(true);
    }
  });

  it("limits editors and reviewers to their assigned stages", () => {
    for (const role of ["editor", "reviewer"] as const) {
      const member = { role, assigned_stages: ["screening" as const] };
      expect(canEditStage(member, "screening")).toBe(true);
      expect(canEditStage(member, "report")).toBe(false);
    }
  });

  it("never lets a viewer edit", () => {
    expect(canEditStage({ role: "viewer", assigned_stages: ["screening"] }, "screening")).toBe(false);
  });
});
