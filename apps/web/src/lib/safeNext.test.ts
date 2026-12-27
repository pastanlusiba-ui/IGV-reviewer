import { expect, it } from "vitest";
import { safeNext } from "./safeNext";

it("keeps paths inside the app", () => {
  expect(safeNext("/projects/1?tab=team")).toBe("/projects/1?tab=team");
});

it("falls back for anything that could leave the app", () => {
  for (const next of [null, "", "projects", "https://evil.test", "//evil.test", "/\\evil.test", "/\t/evil.test", "/.//evil.test"]) {
    expect(safeNext(next)).toBe("/projects");
  }
});
