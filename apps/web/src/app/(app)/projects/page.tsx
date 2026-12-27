import Link from "next/link";
import { ActionForm } from "@/components/ActionForm";
import type { MembershipRole, ReviewProcessStage } from "@/lib/models";
import { reviewStages } from "@/lib/stages";
import { requireUser } from "@/lib/supabase/server";
import { answerInvitation, createProject } from "./actions";

interface ProjectRow {
  id: string;
  title: string;
  review_question: string;
  project_members: { user_id: string; role: MembershipRole }[];
}

interface InvitationRow {
  id: string;
  project_title: string;
  invited_by: string;
  role: MembershipRole;
  assigned_stages: ReviewProcessStage[];
}

export default async function ProjectsPage() {
  const { supabase, user } = await requireUser();
  const [projects, invitations] = await Promise.all([
    supabase
      .from("projects")
      .select("id, title, review_question, project_members(user_id, role)")
      .order("created_at", { ascending: false })
      .overrideTypes<ProjectRow[], { merge: false }>(),
    supabase.rpc("my_invitations")
  ]);
  if (projects.error) throw projects.error;
  if (invitations.error) throw invitations.error;
  const invited = invitations.data as InvitationRow[];

  return (
    <div className="dashboard">
      {invited.map((invitation) => (
        <section className="panel" key={invitation.id}>
          <p className="eyebrow">Invitation</p>
          <h2>{invitation.project_title}</h2>
          <p>
            {invitation.invited_by} invited you as {invitation.role}.{" "}
            {invitation.assigned_stages.length > 0 &&
              `Your stages: ${reviewStages
                .filter((stage) => invitation.assigned_stages.includes(stage.id))
                .map((stage) => stage.short)
                .join(", ")}.`}
          </p>
          <div className="actions">
            <ActionForm action={answerInvitation.bind(null, invitation.id, true)} submit="Join project" />
            <ActionForm
              action={answerInvitation.bind(null, invitation.id, false)}
              submit="Decline"
              confirm="Yes, decline"
              submitClass="secondary"
            />
          </div>
        </section>
      ))}

      <section className="panel">
        <h2>Your projects</h2>
        {projects.data.length === 0 && <p>You have no projects yet. Create one below, or ask a colleague to invite you.</p>}
        <div className="member-list">
          {projects.data.map((project) => (
            <Link className="member-card" href={`/projects/${project.id}`} key={project.id}>
              <strong>{project.title}</strong>
              {project.review_question && <span className="clamp">{project.review_question}</span>}
              <span>
                You are {project.project_members.find((member) => member.user_id === user.id)?.role} ·{" "}
                {project.project_members.length === 1 ? "1 person" : `${project.project_members.length} people`}
              </span>
            </Link>
          ))}
        </div>
      </section>

      <section className="panel">
        <h2>Start a project</h2>
        <ActionForm action={createProject} submit="Create project">
          <label>
            Title
            <input name="title" maxLength={300} required />
          </label>
          <label>
            Review question
            <textarea name="review_question" rows={3} maxLength={4000} />
          </label>
        </ActionForm>
      </section>
    </div>
  );
}
