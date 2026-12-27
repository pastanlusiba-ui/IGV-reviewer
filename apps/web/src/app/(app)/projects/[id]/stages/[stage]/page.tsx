import Link from "next/link";
import { notFound } from "next/navigation";
import { ActionForm } from "@/components/ActionForm";
import { canEditStage } from "@/lib/permissions";
import { loadProject } from "@/lib/project";
import { reviewStages } from "@/lib/stages";
import { saveStageNote } from "../../../actions";

interface StageNote {
  body: string;
  version: number;
  updated_at: string;
  profiles: { full_name: string } | null;
}

export default async function StagePage({ params }: { params: Promise<{ id: string; stage: string }> }) {
  const { id, stage: stageId } = await params;
  const stage = reviewStages.find((item) => item.id === stageId);
  if (!stage) notFound();
  const { supabase, project, me } = await loadProject(id);
  const { data: note, error } = await supabase
    .from("stage_notes")
    .select("body, version, updated_at, profiles(full_name)")
    .eq("project_id", project.id)
    .eq("stage", stage.id)
    .maybeSingle()
    .overrideTypes<StageNote, { merge: false }>();
  if (error) throw error;

  return (
    <div className="dashboard">
      <section className="panel">
        <Link href={`/projects/${project.id}`}>← {project.title}</Link>
        <h1 className="project-title">{stage.title}</h1>
        <p>{stage.purpose}</p>
        <p className="notice">{stage.humanGate}</p>
      </section>

      <section className="panel">
        <h2>Team notes</h2>
        {note && (
          <p>
            Last saved{note.profiles && ` by ${note.profiles.full_name}`} on{" "}
            {new Date(note.updated_at).toLocaleString("en-GB", { dateStyle: "long", timeStyle: "short", timeZone: "UTC" })} UTC
          </p>
        )}
        {canEditStage(me, stage.id) ? (
          <ActionForm action={saveStageNote.bind(null, project.id, stage.id)} submit="Save notes" version={note?.version ?? 0}>
            <textarea name="body" aria-label="Team notes" defaultValue={note?.body} rows={14} maxLength={100000} />
          </ActionForm>
        ) : (
          <>
            <p className="notice">
              {me.role === "viewer"
                ? "You are a viewer, so you can read this stage but not change it."
                : "This stage is not assigned to you, so you can read it but not change it. Ask the project owner if you need it."}
            </p>
            <p className="note-body">{note?.body || "No notes yet."}</p>
          </>
        )}
      </section>
    </div>
  );
}
