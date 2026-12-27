from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

from .schemas import (
    ALL_REVIEW_PROCESS_STAGES,
    AutomationJobSummary,
    MemberSummary,
    ProjectCreate,
    ProjectDetail,
    ProjectMemberInput,
    ProjectUpdate,
    UserSummary,
)


def utc_now() -> datetime:
    return datetime.now(UTC)


def all_review_stages() -> list[str]:
    return list(ALL_REVIEW_PROCESS_STAGES)


def assigned_stages_for(role: str, stages: list[str] | None) -> list[str]:
    if role == "owner":
        return all_review_stages()
    return stages or []


def serialize_assigned_stages(role: str, stages: list[str] | None) -> str:
    return json.dumps(assigned_stages_for(role, stages))


def parse_assigned_stages(value: Any, role: str) -> list[str]:
    if role == "owner":
        return all_review_stages()
    if value is None:
        return all_review_stages()
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return all_review_stages()
        return parsed if isinstance(parsed, list) else all_review_stages()
    return all_review_stages()


def normalize_members(
    members: list[ProjectMemberInput],
    owner: UserSummary,
    owner_member: MemberSummary | None = None,
) -> list[MemberSummary]:
    normalized: list[MemberSummary] = []
    seen_ids: set[str] = set()

    if owner_member:
        normalized.append(
            MemberSummary(
                id=owner_member.id,
                name=owner_member.name,
                email=owner_member.email or owner.email,
                role="owner",
                assigned_stages=all_review_stages(),
            )
        )
        seen_ids.add(owner_member.id)
    else:
        normalized.append(
            MemberSummary(
                id=owner.id,
                name=owner.name,
                email=owner.email,
                role="owner",
                assigned_stages=all_review_stages(),
            )
        )
        seen_ids.add(owner.id)

    for member in members:
        member_id = member.id or f"member_{uuid4().hex[:10]}"
        if member_id in seen_ids or member.role == "owner":
            continue
        normalized.append(
            MemberSummary(
                id=member_id,
                name=member.name,
                email=member.email,
                role=member.role,
                assigned_stages=assigned_stages_for(member.role, member.assigned_stages),
            )
        )
        seen_ids.add(member_id)

    return normalized


class ProjectStore:
    def get_or_create_user(self, email: str, name: str | None = None) -> UserSummary:
        raise NotImplementedError

    def list_projects_for_user(self, user_id: str) -> list[ProjectDetail]:
        raise NotImplementedError

    def get_project_for_user(self, project_id: str, user_id: str) -> ProjectDetail | None:
        raise NotImplementedError

    def create_project(self, payload: ProjectCreate, owner: UserSummary) -> ProjectDetail:
        raise NotImplementedError

    def update_project(self, project_id: str, payload: ProjectUpdate, user: UserSummary) -> ProjectDetail | None:
        raise NotImplementedError


class InMemoryProjectStore(ProjectStore):
    def __init__(self) -> None:
        self.users: dict[str, UserSummary] = {}
        self.projects: dict[str, ProjectDetail] = {}
        self.seeded_users: set[str] = set()

    def get_or_create_user(self, email: str, name: str | None = None) -> UserSummary:
        for user in self.users.values():
            if user.email.lower() == email.lower():
                return user

        inferred_name = name or email.split("@")[0].replace(".", " ").title()
        user = UserSummary(
            id=f"user_{uuid4().hex[:10]}",
            name=inferred_name,
            email=email,
            title="Lead Reviewer",
        )
        self.users[user.id] = user
        self._seed_demo_projects_if_needed(user)
        return user

    def list_projects_for_user(self, user_id: str) -> list[ProjectDetail]:
        return sorted(
            [
                project.model_copy(deep=True)
                for project in self.projects.values()
                if any(member.id == user_id for member in project.members)
            ],
            key=lambda item: item.updated_at,
            reverse=True,
        )

    def get_project_for_user(self, project_id: str, user_id: str) -> ProjectDetail | None:
        project = self.projects.get(project_id)
        if not project:
            return None
        if not any(member.id == user_id for member in project.members):
            return None
        return project.model_copy(deep=True)

    def create_project(self, payload: ProjectCreate, owner: UserSummary) -> ProjectDetail:
        now = utc_now()
        project = ProjectDetail(
            id=f"proj_{uuid4().hex[:10]}",
            title=payload.title,
            review_question=payload.review_question,
            stage="setup",
            health="on_track",
            progress=0.05,
            references_count=0,
            collaborators_count=1,
            updated_at=now,
            team_name="New Team",
            description=None,
            population=None,
            intervention=None,
            comparator=None,
            outcome=None,
            study_design=None,
            human_review_policy="Humans make the final decisions on inclusion, exclusion, extraction, and reporting.",
            ai_assist_policy="AI supports search drafting, summarization, screening suggestions, and drafting support under human supervision.",
            lead=owner,
            members=[MemberSummary(id=owner.id, name=owner.name, email=owner.email, role="owner")],
            automations=[],
            next_actions=[
                "Add collaborators",
                "Import first reference library",
                "Configure screening criteria",
            ],
        )
        self.projects[project.id] = project
        return project.model_copy(deep=True)

    def update_project(self, project_id: str, payload: ProjectUpdate, user: UserSummary) -> ProjectDetail | None:
        current = self.get_project_for_user(project_id, user.id)
        if not current:
            return None

        owner_member = next((member for member in current.members if member.role == "owner"), None)
        members = normalize_members(payload.members, owner=current.lead, owner_member=owner_member)
        updated = ProjectDetail(
            id=current.id,
            title=payload.title,
            review_question=payload.review_question,
            stage=current.stage,
            health=current.health,
            progress=current.progress,
            references_count=current.references_count,
            collaborators_count=len(members),
            updated_at=utc_now(),
            team_name=payload.team_name,
            description=payload.description,
            population=payload.population,
            intervention=payload.intervention,
            comparator=payload.comparator,
            outcome=payload.outcome,
            study_design=payload.study_design,
            human_review_policy=payload.human_review_policy,
            ai_assist_policy=payload.ai_assist_policy,
            lead=current.lead,
            members=members,
            automations=current.automations,
            next_actions=current.next_actions,
        )
        self.projects[project_id] = updated
        return updated.model_copy(deep=True)

    def update_project_snapshot_fields(self, project: ProjectDetail) -> None:
        self.projects[project.id] = project.model_copy(deep=True)

    def _seed_demo_projects_if_needed(self, owner: UserSummary) -> None:
        if owner.id in self.seeded_users:
            return
        self.seeded_users.add(owner.id)
        now = utc_now()
        collaborators = [
            MemberSummary(id=owner.id, name=owner.name, email=owner.email, role="owner"),
            MemberSummary(
                id=f"member_{owner.id}_1",
                name="Grace Nampiima",
                email="grace.nampiima@example.com",
                role="editor",
                assigned_stages=["searching", "screening", "data_extraction", "synthesis_qa"],
            ),
            MemberSummary(
                id=f"member_{owner.id}_2",
                name="Daniel Ocen",
                email="daniel.ocen@example.com",
                role="reviewer",
                assigned_stages=["screening", "full_text_screening"],
            ),
            MemberSummary(
                id=f"member_{owner.id}_3",
                name="Sarah Kigozi",
                email="sarah.kigozi@example.com",
                role="viewer",
                assigned_stages=["report"],
            ),
        ]
        self.projects[f"proj_malaria_{owner.id}"] = ProjectDetail(
            id=f"proj_malaria_{owner.id}",
            title="Malaria Prevention in Pregnancy",
            review_question="Which interventions reduce malaria-related maternal outcomes in East Africa?",
            stage="screening",
            health="on_track",
            progress=0.42,
            references_count=284,
            collaborators_count=len(collaborators),
            updated_at=now - timedelta(hours=2),
            team_name="Maternal Health Lab",
            description=None,
            population=None,
            intervention=None,
            comparator=None,
            outcome=None,
            study_design=None,
            human_review_policy=None,
            ai_assist_policy=None,
            lead=owner,
            members=collaborators,
            automations=[
                AutomationJobSummary(
                    id=f"job_screening_{owner.id}",
                    title="Title and abstract screening batch",
                    status="running",
                    provider="openai",
                    updated_at=now - timedelta(minutes=14),
                ),
                AutomationJobSummary(
                    id=f"job_summary_{owner.id}",
                    title="Weekly synthesis summary",
                    status="queued",
                    provider="openai",
                    updated_at=now - timedelta(minutes=3),
                ),
            ],
            next_actions=[
                "Resolve 12 title and abstract conflicts",
                "Upload 19 missing full-text PDFs",
                "Finalize extraction form fields",
            ],
        )

        self.projects[f"proj_hiv_{owner.id}"] = ProjectDetail(
            id=f"proj_hiv_{owner.id}",
            title="Community HIV Testing Models",
            review_question="Which delivery models improve HIV testing uptake in underserved communities?",
            stage="full_text",
            health="at_risk",
            progress=0.63,
            references_count=143,
            collaborators_count=3,
            updated_at=now - timedelta(days=1),
            team_name="Evidence to Action",
            description=None,
            population=None,
            intervention=None,
            comparator=None,
            outcome=None,
            study_design=None,
            human_review_policy=None,
            ai_assist_policy=None,
            lead=owner,
            members=[
                MemberSummary(id=owner.id, name=owner.name, email=owner.email, role="owner"),
                MemberSummary(
                    id=f"member_{owner.id}_4",
                    name="Esther Ayo",
                    email="esther.ayo@example.com",
                    role="editor",
                    assigned_stages=["full_text_retrieval", "data_extraction", "synthesis_qa"],
                ),
                MemberSummary(
                    id=f"member_{owner.id}_5",
                    name="Mark Ssenfuka",
                    email="mark.ssenfuka@example.com",
                    role="reviewer",
                    assigned_stages=["screening", "full_text_screening"],
                ),
            ],
            automations=[
                AutomationJobSummary(
                    id=f"job_ft_{owner.id}",
                    title="Full-text inclusion suggestion run",
                    status="completed",
                    provider="openai",
                    updated_at=now - timedelta(hours=6),
                )
            ],
            next_actions=[
                "Review excluded full-text rationale",
                "Assign missing quality assessments",
            ],
        )


class PostgresProjectStore(ProjectStore):
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url
        self._ensure_schema()

    def get_or_create_user(self, email: str, name: str | None = None) -> UserSummary:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, name, email, title
                FROM users
                WHERE lower(email) = lower(%s)
                """,
                (email,),
            )
            row = cur.fetchone()
            if row:
                return UserSummary(id=row[0], name=row[1], email=row[2], title=row[3])

            inferred_name = name or email.split("@")[0].replace(".", " ").title()
            user = UserSummary(
                id=f"user_{uuid4().hex[:10]}",
                name=inferred_name,
                email=email,
                title="Lead Reviewer",
            )
            cur.execute(
                """
                INSERT INTO users (id, name, email, title)
                VALUES (%s, %s, %s, %s)
                """,
                (user.id, user.name, user.email, user.title),
            )
        self._seed_demo_projects_if_needed(user)
        return user

    def list_projects_for_user(self, user_id: str) -> list[ProjectDetail]:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT p.id, p.title, p.review_question, p.stage, p.health, p.progress,
                       p.references_count, p.collaborators_count, p.updated_at, p.team_name,
                       p.lead_id, u.name, u.email, u.title, p.description, p.population,
                       p.intervention, p.comparator, p.outcome, p.study_design,
                       p.human_review_policy, p.ai_assist_policy
                FROM projects p
                JOIN project_members pm ON pm.project_id = p.id
                JOIN users u ON u.id = p.lead_id
                WHERE pm.user_id = %s
                ORDER BY p.updated_at DESC
                """,
                (user_id,),
            )
            rows = cur.fetchall()
        return [self._hydrate_project(row) for row in rows]

    def get_project_for_user(self, project_id: str, user_id: str) -> ProjectDetail | None:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT p.id, p.title, p.review_question, p.stage, p.health, p.progress,
                       p.references_count, p.collaborators_count, p.updated_at, p.team_name,
                       p.lead_id, u.name, u.email, u.title, p.description, p.population,
                       p.intervention, p.comparator, p.outcome, p.study_design,
                       p.human_review_policy, p.ai_assist_policy
                FROM projects p
                JOIN project_members pm ON pm.project_id = p.id
                JOIN users u ON u.id = p.lead_id
                WHERE p.id = %s AND pm.user_id = %s
                """,
                (project_id, user_id),
            )
            row = cur.fetchone()
        return self._hydrate_project(row) if row else None

    def create_project(self, payload: ProjectCreate, owner: UserSummary) -> ProjectDetail:
        project_id = f"proj_{uuid4().hex[:10]}"
        now = utc_now()
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO projects (
                    id, title, review_question, stage, health, progress, references_count,
                    collaborators_count, updated_at, team_name, lead_id, description,
                    population, intervention, comparator, outcome, study_design,
                    human_review_policy, ai_assist_policy
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    project_id,
                    payload.title,
                    payload.review_question,
                    "setup",
                    "on_track",
                    0.05,
                    0,
                    1,
                    now,
                    "New Team",
                    owner.id,
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    "Humans make the final decisions on inclusion, exclusion, extraction, and reporting.",
                    "AI supports search drafting, summarization, screening suggestions, and drafting support under human supervision.",
                ),
            )
            cur.execute(
                """
                INSERT INTO project_members (project_id, user_id, role, assigned_stages)
                VALUES (%s, %s, %s, %s::jsonb)
                """,
                (project_id, owner.id, "owner", serialize_assigned_stages("owner", None)),
            )
        return self.get_project_for_user(project_id, owner.id)  # type: ignore[return-value]

    def update_project(self, project_id: str, payload: ProjectUpdate, user: UserSummary) -> ProjectDetail | None:
        current = self.get_project_for_user(project_id, user.id)
        if not current:
            return None

        owner_member = next((member for member in current.members if member.role == "owner"), None)
        members = normalize_members(payload.members, owner=current.lead, owner_member=owner_member)
        now = utc_now()

        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                UPDATE projects
                SET title = %s,
                    review_question = %s,
                    collaborators_count = %s,
                    updated_at = %s,
                    team_name = %s,
                    description = %s,
                    population = %s,
                    intervention = %s,
                    comparator = %s,
                    outcome = %s,
                    study_design = %s,
                    human_review_policy = %s,
                    ai_assist_policy = %s
                WHERE id = %s
                """,
                (
                    payload.title,
                    payload.review_question,
                    len(members),
                    now,
                    payload.team_name,
                    payload.description,
                    payload.population,
                    payload.intervention,
                    payload.comparator,
                    payload.outcome,
                    payload.study_design,
                    payload.human_review_policy,
                    payload.ai_assist_policy,
                    project_id,
                ),
            )
            cur.execute("DELETE FROM project_members WHERE project_id = %s", (project_id,))
            for member in members:
                cur.execute(
                    """
                    INSERT INTO users (id, name, email, title)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE
                    SET name = EXCLUDED.name,
                        email = EXCLUDED.email,
                        title = EXCLUDED.title
                    """,
                    (
                        member.id,
                        member.name,
                        member.email or f"{member.id}@example.com",
                        "Lead Reviewer" if member.role == "owner" else member.role.title(),
                    ),
                )
                cur.execute(
                    """
                    INSERT INTO project_members (project_id, user_id, role, assigned_stages)
                    VALUES (%s, %s, %s, %s::jsonb)
                    """,
                    (
                        project_id,
                        member.id,
                        member.role,
                        serialize_assigned_stages(member.role, member.assigned_stages),
                    ),
                )
        return self.get_project_for_user(project_id, user.id)

    def update_project_snapshot_fields(self, project_id: str, stage: str, progress: float, references_count: int, updated_at: datetime) -> None:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                UPDATE projects
                SET stage = %s, progress = %s, references_count = %s, updated_at = %s
                WHERE id = %s
                """,
                (stage, progress, references_count, updated_at, project_id),
            )

    def _ensure_schema(self) -> None:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    title TEXT NOT NULL
                )
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    review_question TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    health TEXT NOT NULL,
                    progress DOUBLE PRECISION NOT NULL,
                    references_count INTEGER NOT NULL,
                    collaborators_count INTEGER NOT NULL,
                    updated_at TIMESTAMPTZ NOT NULL,
                    team_name TEXT NOT NULL,
                    lead_id TEXT NOT NULL REFERENCES users(id),
                    description TEXT,
                    population TEXT,
                    intervention TEXT,
                    comparator TEXT,
                    outcome TEXT,
                    study_design TEXT,
                    human_review_policy TEXT,
                    ai_assist_policy TEXT
                )
                """
            )
            cur.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS description TEXT")
            cur.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS population TEXT")
            cur.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS intervention TEXT")
            cur.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS comparator TEXT")
            cur.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS outcome TEXT")
            cur.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS study_design TEXT")
            cur.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS human_review_policy TEXT")
            cur.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS ai_assist_policy TEXT")
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS project_members (
                    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    user_id TEXT NOT NULL REFERENCES users(id),
                    role TEXT NOT NULL,
                    assigned_stages JSONB NOT NULL DEFAULT '["searching","screening","full_text_retrieval","full_text_screening","data_extraction","synthesis_qa","report"]'::jsonb,
                    PRIMARY KEY (project_id, user_id)
                )
                """
            )
            cur.execute(
                """
                ALTER TABLE project_members
                ADD COLUMN IF NOT EXISTS assigned_stages JSONB NOT NULL DEFAULT '["searching","screening","full_text_retrieval","full_text_screening","data_extraction","synthesis_qa","report"]'::jsonb
                """
            )

    def _seed_demo_projects_if_needed(self, owner: UserSummary) -> None:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1 FROM projects WHERE lead_id = %s LIMIT 1", (owner.id,))
            if cur.fetchone():
                return

        seeded = InMemoryProjectStore()
        seeded.users[owner.id] = owner
        seeded._seed_demo_projects_if_needed(owner)

        with self._connect() as conn, conn.cursor() as cur:
            for project in seeded.list_projects_for_user(owner.id):
                cur.execute(
                    """
                    INSERT INTO projects (
                        id, title, review_question, stage, health, progress, references_count,
                        collaborators_count, updated_at, team_name, lead_id, description,
                        population, intervention, comparator, outcome, study_design,
                        human_review_policy, ai_assist_policy
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                    """,
                    (
                        project.id,
                        project.title,
                        project.review_question,
                        project.stage,
                        project.health,
                        project.progress,
                        project.references_count,
                        project.collaborators_count,
                        project.updated_at,
                        project.team_name,
                        owner.id,
                        project.description,
                        project.population,
                        project.intervention,
                        project.comparator,
                        project.outcome,
                        project.study_design,
                        project.human_review_policy,
                        project.ai_assist_policy,
                    ),
                )
                for member in project.members:
                    cur.execute(
                        """
                        INSERT INTO users (id, name, email, title)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (id) DO NOTHING
                        """,
                        (
                            member.id,
                            member.name,
                            member.email or f"{member.id}@example.com",
                            "Lead Reviewer" if member.role == "owner" else member.role.title(),
                        ),
                    )
                    cur.execute(
                        """
                        INSERT INTO project_members (project_id, user_id, role, assigned_stages)
                        VALUES (%s, %s, %s, %s::jsonb)
                        ON CONFLICT (project_id, user_id) DO NOTHING
                        """,
                        (
                            project.id,
                            member.id,
                            member.role,
                            serialize_assigned_stages(member.role, member.assigned_stages),
                        ),
                    )

    def _hydrate_project(self, row: Any) -> ProjectDetail:
        project_id = row[0]
        lead = UserSummary(id=row[10], name=row[11], email=row[12], title=row[13])
        members = self._load_members(project_id)
        return ProjectDetail(
            id=row[0],
            title=row[1],
            review_question=row[2],
            stage=row[3],
            health=row[4],
            progress=row[5],
            references_count=row[6],
            collaborators_count=len(members),
            updated_at=row[8],
            team_name=row[9],
            description=row[14],
            population=row[15],
            intervention=row[16],
            comparator=row[17],
            outcome=row[18],
            study_design=row[19],
            human_review_policy=row[20],
            ai_assist_policy=row[21],
            lead=lead,
            members=members,
            automations=[],
            next_actions=[
                "Review collaboration assignments",
                "Continue the current review stage with shared sync enabled",
                "Resolve any pending workspace conflicts before export",
            ],
        )

    def _load_members(self, project_id: str) -> list[MemberSummary]:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT u.id, u.name, u.email, pm.role, pm.assigned_stages
                FROM project_members pm
                JOIN users u ON u.id = pm.user_id
                WHERE pm.project_id = %s
                ORDER BY CASE pm.role
                    WHEN 'owner' THEN 0
                    WHEN 'editor' THEN 1
                    WHEN 'reviewer' THEN 2
                    ELSE 3
                END, u.name
                """,
                (project_id,),
            )
            rows = cur.fetchall()
        return [
            MemberSummary(
                id=row[0],
                name=row[1],
                email=row[2],
                role=row[3],
                assigned_stages=parse_assigned_stages(row[4], row[3]),
            )
            for row in rows
        ]

    def _connect(self) -> Any:
        from psycopg import connect

        return connect(self.database_url, autocommit=True)


def build_project_store(database_url: str | None) -> ProjectStore:
    if database_url and database_url.startswith(("postgres://", "postgresql://")):
        return PostgresProjectStore(database_url)
    return InMemoryProjectStore()
