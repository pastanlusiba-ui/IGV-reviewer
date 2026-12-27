import { NextRequest } from "next/server";
import { afterEach, expect, it, vi } from "vitest";

afterEach(() => {
  vi.unstubAllEnvs();
  vi.resetModules();
});

async function post(body: unknown) {
  const { POST } = await import("./route");
  return POST(new NextRequest("http://localhost/api/ai", { method: "POST", body: JSON.stringify(body) }));
}

it("says AI is unavailable without a key, rather than inventing a suggestion", async () => {
  vi.stubEnv("OPENAI_API_KEY", "");
  const response = await post({ provider: "openai" });
  expect(response.status).toBe(501);
  const body = await response.json();
  expect(body.error).toMatch(/not configured/);
  expect(body).not.toHaveProperty("decision");
});

it("never returns the key to the browser", async () => {
  vi.stubEnv("OPENAI_API_KEY", "test-key-value");
  const response = await post({ provider: "openai" });
  expect(await response.text()).not.toContain("test-key-value");
});
