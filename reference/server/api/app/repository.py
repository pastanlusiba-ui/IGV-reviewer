from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4

from .config import settings
from .project_store import InMemoryProjectStore, PostgresProjectStore, build_project_store
from .schemas import (
    AIProviderCatalogEntry,
    AuthToken,
    ProjectCreate,
    ProjectDetail,
    ProjectSummary,
    ProjectUpdate,
    ProjectWorkspaceSnapshot,
    UserSummary,
    WorkspaceConflictRecord,
)
from .workspace_store import WorkspaceConflictError, build_workspace_store


@dataclass
class SessionRecord:
    token: str
    user: UserSummary


class Repository:
    def __init__(self) -> None:
        self.project_store = build_project_store(settings.database_url)
        self.workspace_store = build_workspace_store(settings.database_url)
        self.ai_provider_catalog = [
            AIProviderCatalogEntry(
                id="openai",
                display_name="ChatGPT / OpenAI",
                pricing_headline="API access is billed separately from ChatGPT subscriptions.",
                managed_access_note="Managed access depends on app-hosted credits or workspace quotas.",
                officially_free_tier=False,
            ),
            AIProviderCatalogEntry(
                id="gemini",
                display_name="Gemini",
                pricing_headline="Gemini may have an official free tier depending on environment and usage.",
                managed_access_note="Managed access maps naturally to Gemini free-tier style onboarding.",
                officially_free_tier=True,
            ),
            AIProviderCatalogEntry(
                id="perplexity",
                display_name="Perplexity",
                pricing_headline="Perplexity API is generally paid.",
                managed_access_note="Managed access may be limited because the provider is usually paid.",
                officially_free_tier=False,
            ),
            AIProviderCatalogEntry(
                id="deepseek",
                display_name="DeepSeek",
                pricing_headline="DeepSeek is typically low-cost rather than reliably free.",
                managed_access_note="Managed access may be available, but free usage should not be assumed.",
                officially_free_tier=False,
            ),
        ]
        self.sessions: dict[str, SessionRecord] = {}

    def login(self, email: str) -> AuthToken:
        user = self.project_store.get_or_create_user(email)
        token = f"igv_{uuid4().hex}"
        self.sessions[token] = SessionRecord(token=token, user=user)
        return AuthToken(access_token=token)

    def user_for_token(self, token: str) -> UserSummary | None:
        record = self.sessions.get(token)
        return record.user if record else None

    def list_projects(self, user: UserSummary) -> list[ProjectSummary]:
        projects = [self._project_with_workspace(project, user.id) for project in self.project_store.list_projects_for_user(user.id)]
        return [ProjectSummary(**project.model_dump()) for project in projects]

    def get_project(self, project_id: str, user: UserSummary) -> ProjectDetail | None:
        project = self.project_store.get_project_for_user(project_id, user.id)
        if not project:
            return None
        return self._project_with_workspace(project, user.id)

    def create_project(self, payload: ProjectCreate, user: UserSummary) -> ProjectDetail:
        return self.project_store.create_project(payload, user)

    def update_project(self, project_id: str, payload: ProjectUpdate, user: UserSummary) -> ProjectDetail | None:
        return self.project_store.update_project(project_id, payload, user)

    def get_workspace(self, project_id: str, user: UserSummary) -> ProjectWorkspaceSnapshot | None:
        project = self.project_store.get_project_for_user(project_id, user.id)
        if not project:
            return None
        return self.workspace_store.get_workspace(project_id)

    def save_workspace(self, project_id: str, snapshot: ProjectWorkspaceSnapshot, user: UserSummary) -> ProjectWorkspaceSnapshot | None:
        project = self.project_store.get_project_for_user(project_id, user.id)
        if not project:
            return None

        saved_snapshot = self.workspace_store.save_workspace(project_id, snapshot)
        if isinstance(self.project_store, PostgresProjectStore):
            self.project_store.update_project_snapshot_fields(
                project_id=project_id,
                stage=saved_snapshot.stage,
                progress=saved_snapshot.progress,
                references_count=saved_snapshot.references_count,
                updated_at=saved_snapshot.updated_at,
            )
        elif isinstance(self.project_store, InMemoryProjectStore):
            project.stage = saved_snapshot.stage
            project.progress = saved_snapshot.progress
            project.references_count = saved_snapshot.references_count
            project.updated_at = saved_snapshot.updated_at
            self.project_store.update_project_snapshot_fields(project)
        return saved_snapshot

    def list_workspace_conflicts(self, project_id: str, user: UserSummary) -> list[WorkspaceConflictRecord]:
        project = self.project_store.get_project_for_user(project_id, user.id)
        if not project:
            return []
        return self.workspace_store.list_conflicts(project_id)

    def list_ai_providers(self) -> list[AIProviderCatalogEntry]:
        return self.ai_provider_catalog

    def _project_with_workspace(self, project: ProjectDetail, user_id: str) -> ProjectDetail:
        hydrated = project.model_copy(deep=True)
        snapshot = self.workspace_store.get_workspace(project.id)
        if snapshot:
            hydrated.stage = snapshot.stage
            hydrated.progress = snapshot.progress
            hydrated.references_count = snapshot.references_count
            hydrated.updated_at = snapshot.updated_at
        return hydrated


repository = Repository()

__all__ = ["WorkspaceConflictError", "repository"]
