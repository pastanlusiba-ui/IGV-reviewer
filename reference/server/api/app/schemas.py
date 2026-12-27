from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


ProjectStage = Literal["setup", "search", "screening", "full_text", "extraction", "synthesis", "reporting"]
ProjectHealth = Literal["on_track", "at_risk", "blocked"]
MembershipRole = Literal["owner", "editor", "reviewer", "viewer"]
ReviewProcessStage = Literal[
    "searching",
    "screening",
    "full_text_retrieval",
    "full_text_screening",
    "data_extraction",
    "synthesis_qa",
    "report",
]
ALL_REVIEW_PROCESS_STAGES: list[ReviewProcessStage] = [
    "searching",
    "screening",
    "full_text_retrieval",
    "full_text_screening",
    "data_extraction",
    "synthesis_qa",
    "report",
]
JobStatus = Literal["queued", "running", "completed", "failed"]
AIProviderName = Literal["openai", "gemini", "perplexity", "deepseek"]


class LoginRequest(BaseModel):
    email: str
    password: str


class AuthToken(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 3600


class UserSummary(BaseModel):
    id: str
    name: str
    email: str
    title: str


class MemberSummary(BaseModel):
    id: str
    name: str
    email: str | None = None
    role: MembershipRole
    assigned_stages: list[ReviewProcessStage] = Field(default_factory=lambda: ALL_REVIEW_PROCESS_STAGES.copy())


class AutomationJobSummary(BaseModel):
    id: str
    title: str
    status: JobStatus
    provider: str
    updated_at: datetime


class ProjectSummary(BaseModel):
    id: str
    title: str
    review_question: str
    stage: ProjectStage
    health: ProjectHealth
    progress: float = Field(ge=0.0, le=1.0)
    references_count: int
    collaborators_count: int
    updated_at: datetime


class ProjectDetail(ProjectSummary):
    team_name: str
    description: str | None = None
    population: str | None = None
    intervention: str | None = None
    comparator: str | None = None
    outcome: str | None = None
    study_design: str | None = None
    human_review_policy: str | None = None
    ai_assist_policy: str | None = None
    lead: UserSummary
    members: list[MemberSummary]
    automations: list[AutomationJobSummary]
    next_actions: list[str]


class ProjectCreate(BaseModel):
    title: str
    review_question: str


class ProjectMemberInput(BaseModel):
    id: str | None = None
    name: str
    email: str | None = None
    role: MembershipRole
    assigned_stages: list[ReviewProcessStage] = Field(default_factory=lambda: ALL_REVIEW_PROCESS_STAGES.copy())


class ProjectUpdate(BaseModel):
    title: str
    review_question: str
    team_name: str
    description: str | None = None
    population: str | None = None
    intervention: str | None = None
    comparator: str | None = None
    outcome: str | None = None
    study_design: str | None = None
    human_review_policy: str | None = None
    ai_assist_policy: str | None = None
    members: list[ProjectMemberInput]


class AIProviderCatalogEntry(BaseModel):
    id: AIProviderName
    display_name: str
    pricing_headline: str
    managed_access_note: str
    officially_free_tier: bool


class ProjectWorkspaceSnapshot(BaseModel):
    project_id: str
    updated_at: datetime
    stage: ProjectStage
    progress: float = Field(ge=0.0, le=1.0)
    references_count: int
    version: int = Field(default=1, ge=1)
    base_version: int | None = Field(default=None, ge=1)
    updated_by: str | None = None
    editor_name: str | None = None
    payload: dict


class WorkspaceConflictRecord(BaseModel):
    id: str
    project_id: str
    created_at: datetime
    client_base_version: int | None = None
    server_version: int
    updated_by: str | None = None
    editor_name: str | None = None
    summary: str


class WorkspaceConflictResponse(BaseModel):
    message: str
    latest_snapshot: ProjectWorkspaceSnapshot
    conflict: WorkspaceConflictRecord
