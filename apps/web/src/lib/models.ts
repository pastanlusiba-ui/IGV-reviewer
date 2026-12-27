export type MembershipRole = "owner" | "editor" | "reviewer" | "viewer";

export type ReviewProcessStage =
  | "searching"
  | "screening"
  | "full_text_retrieval"
  | "full_text_screening"
  | "data_extraction"
  | "synthesis_qa"
  | "report";

export interface Member {
  user_id: string;
  role: MembershipRole;
  assigned_stages: ReviewProcessStage[];
  profiles: { full_name: string; email: string };
}

export interface Invitation {
  id: string;
  email: string;
  role: MembershipRole;
  assigned_stages: ReviewProcessStage[];
}

export interface Project {
  id: string;
  title: string;
  review_question: string;
  population: string;
  intervention: string;
  comparator: string;
  outcome: string;
  version: number;
  project_members: Member[];
}

/** What a server action tells the form that called it. */
export interface ActionResult {
  ok: boolean;
  message: string;
  /** The new version number after a save, so the next save is checked against it. */
  version?: number;
}
