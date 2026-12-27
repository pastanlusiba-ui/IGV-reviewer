import Link from "next/link";
import { ActionForm } from "@/components/ActionForm";
import type { Invitation, MembershipRole, ReviewProcessStage } from "@/lib/models";
import { canEditDetails, canEditStage } from "@/lib/permissions";
import { loadProject } from "@/lib/project";
import { reviewStages } from "@/lib/stages";
import { invite, removeMember, saveDetails, updateMember, withdrawInvitation } from "../actions";

const details = [
  { name: "review_question", label: "Review question" },
  { name: "population", label: "Population" },
  { name: "intervention", label: "Intervention" },
  { name: "comparator", label: "Comparator" },
  { name: "outcome", label: "Outcome" }
] as const;

function stageNames(role: MembershipRole, stages: ReviewProcessStage[]) {
  if (role === "owner") return "Can edit every stage";
  if (role === "viewer") return "Can read everything, cannot edit";
  if (stages.length === 0) return "No stages assigned yet";
  return reviewStages
    .filter((stage) => stages.includes(stage.id))
    .map((stage) => stage.short)
    .join(", ");
}

function RoleAndStages({ role = "reviewer", stages = [] }: { role?: MembershipRole; stages?: ReviewProcessStage[] }) {
  return (
    <>
      <label>
        Role
        <select name="role" defaultValue={role}>
          <option value="editor">Editor: project details and assigned stages</option>
          <option value="reviewer">Reviewer: assigned stages</option>
          <option value="viewer">Viewer: read only</option>
        </select>
      </label>
      <fieldset className="chips">
        <legend>Assigned stages</legend>
        {reviewStages.map((stage) => (
          <label className="chip" key={stage.id}>
            <input type="checkbox" name="stages" value={stage.id} defaultChecked={stages.includes(stage.id)} />
            {stage.short}
          </label>
        ))}
      </fieldset>
    </>
  );
}

export default async function ProjectPage({ params }: { params: Promise<{ id: string }> }) {
  const { supabase, project, me } = await loadProject((await params).id);
  const isOwner = me.role === "owner";
  const invitations = await supabase
    .from("project_invitations")
    .select("id, email, role, assigned_stages")
    .eq("project_id", project.id)
    .order("created_at")
    .overrideTypes<Invitation[], { merge: false }>();
  if (invitations.error) throw invitations.error;

  return (
    <div className="dashboard">
      <section className="panel">
        <p className="eyebrow">You are {me.role}</p>
        <h1 className="project-title">{project.title}</h1>
        {project.review_question && <p>{project.review_question}</p>}
      </section>

      <section className="panel">
        <h2>Review stages</h2>
        <p>Everyone on the team can read every stage. Only the owner and the people assigned to a stage can change it.</p>
        <div className="stage-grid">
          {reviewStages.map((stage) => {
            const allowed = canEditStage(me, stage.id);
            const editors = project.project_members.filter((member) => canEditStage(member, stage.id)).length;
            return (
              <Link
                key={stage.id}
                className={`stage-card ${stage.tone} ${allowed ? "" : "locked"}`}
                href={`/projects/${project.id}/stages/${stage.id}`}
              >
                <span className="stage-icon" aria-hidden>{stage.icon}</span>
                <strong>{stage.title}</strong>
                <span>{editors === 1 ? "1 person can edit" : `${editors} people can edit`}</span>
                <small>{allowed ? "You can edit" : "Read only for you"}</small>
              </Link>
            );
          })}
        </div>
      </section>

      <section className="panel">
        <h2>Project details</h2>
        {canEditDetails(me) ? (
          <ActionForm action={saveDetails.bind(null, project.id)} submit="Save details" version={project.version}>
            <label>
              Title
              <input name="title" defaultValue={project.title} maxLength={300} required />
            </label>
            {details.map(({ name, label }) => (
              <label key={name}>
                {label}
                <textarea name={name} defaultValue={project[name]} rows={2} maxLength={4000} />
              </label>
            ))}
          </ActionForm>
        ) : (
          <dl>
            {details.map(({ name, label }) => (
              <div key={name}>
                <dt>{label}</dt>
                <dd>{project[name] || "Not filled in yet"}</dd>
              </div>
            ))}
          </dl>
        )}
      </section>

      <section className="panel">
        <h2>Team</h2>
        <div className="member-list">
          {project.project_members.map((member) => (
            <div className="member-card" key={member.user_id}>
              <div>
                <strong>{member.profiles.full_name}</strong> <span>{member.profiles.email}</span>
              </div>
              <span>
                {member.role}. {stageNames(member.role, member.assigned_stages)}
              </span>
              {isOwner && member.role !== "owner" && (
                <details>
                  <summary>Change role or stages</summary>
                  <ActionForm action={updateMember.bind(null, project.id, member.user_id)} submit="Save" submitClass="secondary">
                    <RoleAndStages role={member.role} stages={member.assigned_stages} />
                  </ActionForm>
                  <ActionForm
                    action={removeMember.bind(null, project.id, member.user_id)}
                    submit="Remove from project"
                    confirm={`Yes, remove ${member.profiles.full_name}`}
                    submitClass="secondary"
                  />
                </details>
              )}
              {!isOwner && member.user_id === me.user_id && (
                <ActionForm
                  action={removeMember.bind(null, project.id, member.user_id)}
                  submit="Leave project"
                  confirm="Yes, leave this project"
                  submitClass="secondary"
                />
              )}
            </div>
          ))}
          {invitations.data.map((invitation) => (
            <div className="member-card" key={invitation.id}>
              <strong>{invitation.email}</strong>
              <span>
                Invited as {invitation.role}, not joined yet. {stageNames(invitation.role, invitation.assigned_stages)}
              </span>
              <ActionForm
                action={withdrawInvitation.bind(null, project.id, invitation.id)}
                submit="Withdraw invitation"
                submitClass="secondary"
              />
            </div>
          ))}
        </div>
      </section>

      {isOwner && (
        <section className="panel">
          <h2>Invite someone</h2>
          <ActionForm action={invite.bind(null, project.id)} submit="Save invitation" clearOnSuccess>
            <label>
              Their email
              <input name="email" type="email" maxLength={320} required />
            </label>
            <RoleAndStages />
          </ActionForm>
        </section>
      )}
    </div>
  );
}
