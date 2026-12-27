// Runs the permission rules against a real Supabase, with several signed-in people.
// Needs API_URL, ANON_KEY and SERVICE_ROLE_KEY from `supabase status -o env`.
import { createClient, type SupabaseClient } from "@supabase/supabase-js";
import { randomUUID } from "node:crypto";
import { beforeAll, describe, expect, it } from "vitest";

const url = process.env.API_URL!;
const anonKey = process.env.ANON_KEY!;
const run = randomUUID().slice(0, 8);
const password = "correct horse battery";
const options = { auth: { persistSession: false, autoRefreshToken: false } };

type Person = { id: string; email: string; db: SupabaseClient };

async function signUp(name: string, confirmed = true): Promise<Person> {
  const email = `${name}-${run}@example.com`;
  const admin = createClient(url, process.env.SERVICE_ROLE_KEY!, options);
  const { data, error } = await admin.auth.admin.createUser({
    email,
    password,
    email_confirm: confirmed,
    user_metadata: { full_name: name }
  });
  if (error) throw error;
  const db = createClient(url, anonKey, options);
  if (confirmed) {
    const signedIn = await db.auth.signInWithPassword({ email, password });
    if (signedIn.error) throw signedIn.error;
  }
  return { id: data.user.id, email, db };
}

let owner: Person, editor: Person, reviewer: Person, viewer: Person, outsider: Person;
let projectId: string;

async function invite(person: Pick<Person, "email">, role: string, stages: string[]) {
  return owner.db
    .from("project_invitations")
    .insert({ project_id: projectId, email: person.email.toUpperCase(), role, assigned_stages: stages });
}

async function join(person: Person, role: string, stages: string[]) {
  expect((await invite(person, role, stages)).error).toBeNull();
  const { data } = await person.db.rpc("my_invitations");
  const { data: joined, error } = await person.db.rpc("answer_invitation", {
    p_invitation_id: data[0].id,
    p_accept: true
  });
  expect(error).toBeNull();
  expect(joined).toBe(projectId);
}

function saveNote(person: Person, stage: string, version: number, body = "note") {
  return person.db.rpc("save_stage_note", { p_project_id: projectId, p_stage: stage, p_version: version, p_body: body });
}

function saveDetails(person: Person, version: number, title: string) {
  return person.db.rpc("save_project_details", {
    p_project_id: projectId,
    p_version: version,
    p_title: title,
    p_review_question: "Question",
    p_population: "",
    p_intervention: "",
    p_comparator: "",
    p_outcome: ""
  });
}

beforeAll(async () => {
  [owner, editor, reviewer, viewer, outsider] = await Promise.all(
    ["owner", "editor", "reviewer", "viewer", "outsider"].map((name) => signUp(name))
  );
  const { data, error } = await owner.db.rpc("create_project", { p_title: "Malaria review" });
  if (error) throw error;
  projectId = data;
  await join(editor, "editor", ["searching"]);
  await join(reviewer, "reviewer", ["screening"]);
  await join(viewer, "viewer", ["report"]);
}, 30_000);

describe("who can see a project", () => {
  it("shows the same project and team to every member", async () => {
    for (const person of [owner, editor, reviewer, viewer]) {
      const { data } = await person.db.from("projects").select("title, project_members(profiles(full_name))").single();
      expect(data?.title).toBe("Malaria review");
      expect(data?.project_members).toHaveLength(4);
    }
  });

  it("shows nothing to a signed-in outsider", async () => {
    for (const table of ["projects", "project_members", "project_invitations", "stage_notes"]) {
      const { data, error } = await outsider.db.from(table).select("*");
      expect(error).toBeNull();
      expect(data).toEqual([]);
    }
    const { data } = await outsider.db.from("profiles").select("id");
    expect(data).toEqual([{ id: outsider.id }]);
  });

  it("refuses everything to someone who is not signed in", async () => {
    const visitor = createClient(url, anonKey, options);
    for (const table of ["profiles", "projects", "project_members", "project_invitations", "stage_notes"]) {
      expect((await visitor.from(table).select("*")).error?.code).toBe("42501");
    }
    expect((await visitor.rpc("create_project", { p_title: "x" })).error?.code).toBe("42501");
    expect((await visitor.rpc("my_invitations")).error?.code).toBe("42501");
  });
});

describe("stage notes", () => {
  it("lets assigned people save, and everyone in the project read", async () => {
    expect((await saveNote(reviewer, "screening", 0, "from the reviewer")).data).toBe(1);
    expect((await saveNote(owner, "screening", 1, "from the owner")).data).toBe(2);
    const { data } = await viewer.db.from("stage_notes").select("body, version, updated_by").eq("stage", "screening").single();
    expect(data).toEqual({ body: "from the owner", version: 2, updated_by: owner.id });
  });

  it("refuses an unassigned stage, a viewer, and an outsider", async () => {
    expect((await saveNote(reviewer, "report", 0)).error?.code).toBe("42501");
    expect((await saveNote(editor, "report", 0)).error?.code).toBe("42501");
    expect((await saveNote(viewer, "report", 0)).error?.code).toBe("42501");
    expect((await saveNote(outsider, "report", 0)).error?.code).toBe("42501");
    const { data } = await owner.db.from("stage_notes").select("stage").eq("stage", "report");
    expect(data).toEqual([]);
  });

  it("does not let an older copy replace a newer one", async () => {
    expect((await saveNote(editor, "searching", 0, "first")).data).toBe(1);
    expect((await saveNote(owner, "searching", 0, "late")).error?.code).toBe("PT409");
    expect((await saveNote(editor, "searching", 1, "second")).data).toBe(2);
    expect((await saveNote(owner, "searching", 1, "late")).error?.code).toBe("PT409");
    const { data } = await owner.db.from("stage_notes").select("body").eq("stage", "searching").single();
    expect(data?.body).toBe("second");
  });

  it("cannot be written around the save function", async () => {
    const row = { project_id: projectId, stage: "report", body: "x" };
    expect((await owner.db.from("stage_notes").insert(row)).error?.code).toBe("42501");
    expect((await owner.db.from("stage_notes").update({ body: "x" }).eq("project_id", projectId)).error?.code).toBe("42501");
    expect((await owner.db.from("stage_notes").delete().eq("project_id", projectId)).error?.code).toBe("42501");
  });
});

describe("project details", () => {
  it("can be changed by the owner and editors only, without overwriting", async () => {
    expect((await saveDetails(editor, 1, "Malaria review v2")).data).toBe(2);
    expect((await saveDetails(owner, 1, "late")).error?.code).toBe("PT409");
    for (const person of [reviewer, viewer, outsider]) {
      expect((await saveDetails(person, 2, "no")).error?.code).toBe("42501");
    }
    expect((await owner.db.from("projects").update({ title: "x" }).eq("id", projectId)).error?.code).toBe("42501");
    expect((await owner.db.from("projects").select("title").single()).data?.title).toBe("Malaria review v2");
    expect((await saveDetails(owner, 2, "Malaria review")).data).toBe(3);
  });
});

describe("team changes", () => {
  const members = (person: Person) => person.db.from("project_members");

  it("lets only the owner change roles and stages", async () => {
    for (const person of [editor, reviewer, viewer, outsider]) {
      const { data } = await members(person).update({ role: "editor" }).eq("user_id", person.id).select();
      expect(data).toEqual([]);
    }
    const changed = await members(owner)
      .update({ assigned_stages: ["screening", "data_extraction"] })
      .eq("user_id", reviewer.id)
      .select("assigned_stages")
      .single();
    expect(changed.data?.assigned_stages).toEqual(["screening", "data_extraction"]);
    expect((await saveNote(reviewer, "data_extraction", 0)).data).toBe(1);
  });

  it("never makes a second owner, or removes the first", async () => {
    expect((await members(owner).update({ role: "owner" }).eq("user_id", editor.id)).error?.code).toBe("42501");
    expect((await invite({ email: "x@example.com" }, "owner", [])).error).not.toBeNull();
    expect((await members(owner).update({ role: "viewer" }).eq("user_id", owner.id).select()).data).toEqual([]);
    expect((await members(owner).delete().eq("user_id", owner.id).select()).data).toEqual([]);
  });

  it("does not let anyone add themselves or move a membership", async () => {
    const row = { project_id: projectId, user_id: outsider.id, role: "editor" };
    expect((await members(outsider).insert(row)).error?.code).toBe("42501");
    expect((await members(owner).update({ user_id: outsider.id }).eq("user_id", viewer.id)).error?.code).toBe("42501");
  });

  it("stops access as soon as someone is removed or leaves", async () => {
    const [removed, leaver] = await Promise.all([signUp("removed"), signUp("leaver")]);
    await join(removed, "editor", ["report"]);
    await join(leaver, "editor", ["report"]);
    expect((await members(removed).delete().eq("user_id", leaver.id).select()).data).toEqual([]);
    await members(owner).delete().eq("user_id", removed.id);
    await members(leaver).delete().eq("user_id", leaver.id);
    for (const person of [removed, leaver]) {
      expect((await person.db.from("projects").select("id")).data).toEqual([]);
      expect((await saveNote(person, "report", 0)).error?.code).toBe("42501");
    }
  });
});

describe("invitations", () => {
  it("can be sent and seen by the owner only", async () => {
    for (const person of [editor, reviewer, viewer, outsider]) {
      const row = { project_id: projectId, email: "friend@example.com", role: "editor" };
      expect((await person.db.from("project_invitations").insert(row)).error?.code).toBe("42501");
      expect((await person.db.from("project_invitations").select("*")).data).toEqual([]);
    }
  });

  it("can be answered only by the invited person, once", async () => {
    const guest = await signUp("guest");
    await invite(guest, "viewer", []);
    const { data: seen } = await guest.db.rpc("my_invitations");
    expect(seen).toMatchObject([{ project_title: "Malaria review", invited_by: "owner", role: "viewer" }]);
    expect((await outsider.db.rpc("my_invitations")).data).toEqual([]);
    const answer = { p_invitation_id: seen[0].id, p_accept: true };
    expect((await outsider.db.rpc("answer_invitation", answer)).error?.code).toBe("P0002");
    expect((await guest.db.rpc("answer_invitation", { ...answer, p_accept: false })).error).toBeNull();
    expect((await guest.db.rpc("answer_invitation", answer)).error?.code).toBe("P0002");
    expect((await guest.db.from("projects").select("id")).data).toEqual([]);
  });

  it("cannot be claimed by an account that has not confirmed its email", async () => {
    const unconfirmed = await signUp("unconfirmed", false);
    await invite(unconfirmed, "editor", ["report"]);
    const { error } = await unconfirmed.db.auth.signInWithPassword({ email: unconfirmed.email, password });
    expect(error?.code).toBe("email_not_confirmed");
  });

  it("cannot be sent twice to the same address", async () => {
    await invite({ email: "twice@example.com" }, "viewer", []);
    expect((await invite({ email: "Twice@example.com" }, "viewer", [])).error?.code).toBe("23505");
  });
});
