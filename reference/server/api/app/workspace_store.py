from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from .schemas import ProjectWorkspaceSnapshot, WorkspaceConflictRecord


def utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass
class WorkspaceConflictError(Exception):
    latest_snapshot: ProjectWorkspaceSnapshot
    conflict: WorkspaceConflictRecord


class WorkspaceStore:
    def get_workspace(self, project_id: str) -> ProjectWorkspaceSnapshot | None:
        raise NotImplementedError

    def save_workspace(self, project_id: str, snapshot: ProjectWorkspaceSnapshot) -> ProjectWorkspaceSnapshot:
        raise NotImplementedError

    def list_conflicts(self, project_id: str) -> list[WorkspaceConflictRecord]:
        return []


class InMemoryWorkspaceStore(WorkspaceStore):
    def __init__(self) -> None:
        self.workspaces: dict[str, ProjectWorkspaceSnapshot] = {}
        self.conflicts: dict[str, list[WorkspaceConflictRecord]] = {}

    def get_workspace(self, project_id: str) -> ProjectWorkspaceSnapshot | None:
        return self.workspaces.get(project_id)

    def save_workspace(self, project_id: str, snapshot: ProjectWorkspaceSnapshot) -> ProjectWorkspaceSnapshot:
        current = self.workspaces.get(project_id)
        if current and snapshot.base_version != current.version:
            conflict = WorkspaceConflictRecord(
                id=f"conflict_{uuid4().hex}",
                project_id=project_id,
                created_at=utc_now(),
                client_base_version=snapshot.base_version,
                server_version=current.version,
                updated_by=current.updated_by,
                editor_name=current.editor_name,
                summary="The shared project changed on the server before this save completed.",
            )
            self.conflicts.setdefault(project_id, []).insert(0, conflict)
            raise WorkspaceConflictError(latest_snapshot=current, conflict=conflict)

        next_version = (current.version + 1) if current else 1
        saved_snapshot = snapshot.model_copy(
            update={
                "version": next_version,
                "base_version": next_version,
            }
        )
        self.workspaces[project_id] = saved_snapshot
        return saved_snapshot

    def list_conflicts(self, project_id: str) -> list[WorkspaceConflictRecord]:
        return self.conflicts.get(project_id, [])


class PostgresWorkspaceStore(WorkspaceStore):
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url
        self._ensure_schema()

    def get_workspace(self, project_id: str) -> ProjectWorkspaceSnapshot | None:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT project_id, updated_at, stage, progress, references_count, version,
                       base_version, updated_by, editor_name, payload
                FROM workspace_snapshots
                WHERE project_id = %s
                """,
                (project_id,),
            )
            row = cur.fetchone()
        return self._row_to_snapshot(row) if row else None

    def save_workspace(self, project_id: str, snapshot: ProjectWorkspaceSnapshot) -> ProjectWorkspaceSnapshot:
        current = self.get_workspace(project_id)
        if current and snapshot.base_version != current.version:
            conflict = WorkspaceConflictRecord(
                id=f"conflict_{uuid4().hex}",
                project_id=project_id,
                created_at=utc_now(),
                client_base_version=snapshot.base_version,
                server_version=current.version,
                updated_by=current.updated_by,
                editor_name=current.editor_name,
                summary="The shared project changed on the server before this save completed.",
            )
            self._insert_conflict(conflict)
            raise WorkspaceConflictError(latest_snapshot=current, conflict=conflict)

        next_version = (current.version + 1) if current else 1
        saved_snapshot = snapshot.model_copy(
            update={
                "version": next_version,
                "base_version": next_version,
            }
        )
        payload = saved_snapshot.model_dump(mode="json")

        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO workspace_snapshots (
                    project_id, updated_at, stage, progress, references_count, version,
                    base_version, updated_by, editor_name, payload
                ) VALUES (
                    %(project_id)s, %(updated_at)s, %(stage)s, %(progress)s, %(references_count)s,
                    %(version)s, %(base_version)s, %(updated_by)s, %(editor_name)s, %(payload)s::jsonb
                )
                ON CONFLICT (project_id) DO UPDATE SET
                    updated_at = EXCLUDED.updated_at,
                    stage = EXCLUDED.stage,
                    progress = EXCLUDED.progress,
                    references_count = EXCLUDED.references_count,
                    version = EXCLUDED.version,
                    base_version = EXCLUDED.base_version,
                    updated_by = EXCLUDED.updated_by,
                    editor_name = EXCLUDED.editor_name,
                    payload = EXCLUDED.payload
                """,
                {
                    "project_id": payload["project_id"],
                    "updated_at": payload["updated_at"],
                    "stage": payload["stage"],
                    "progress": payload["progress"],
                    "references_count": payload["references_count"],
                    "version": payload["version"],
                    "base_version": payload["base_version"],
                    "updated_by": payload["updated_by"],
                    "editor_name": payload["editor_name"],
                    "payload": json.dumps(payload["payload"]),
                },
            )
        return saved_snapshot

    def list_conflicts(self, project_id: str) -> list[WorkspaceConflictRecord]:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, project_id, created_at, client_base_version, server_version,
                       updated_by, editor_name, summary
                FROM workspace_conflicts
                WHERE project_id = %s
                ORDER BY created_at DESC
                """,
                (project_id,),
            )
            rows = cur.fetchall()
        return [self._row_to_conflict(row) for row in rows]

    def _ensure_schema(self) -> None:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS workspace_snapshots (
                    project_id TEXT PRIMARY KEY,
                    updated_at TIMESTAMPTZ NOT NULL,
                    stage TEXT NOT NULL,
                    progress DOUBLE PRECISION NOT NULL,
                    references_count INTEGER NOT NULL,
                    version INTEGER NOT NULL,
                    base_version INTEGER,
                    updated_by TEXT,
                    editor_name TEXT,
                    payload JSONB NOT NULL
                )
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS workspace_conflicts (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL,
                    client_base_version INTEGER,
                    server_version INTEGER NOT NULL,
                    updated_by TEXT,
                    editor_name TEXT,
                    summary TEXT NOT NULL
                )
                """
            )

    def _insert_conflict(self, conflict: WorkspaceConflictRecord) -> None:
        payload = conflict.model_dump(mode="json")
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO workspace_conflicts (
                    id, project_id, created_at, client_base_version, server_version,
                    updated_by, editor_name, summary
                ) VALUES (
                    %(id)s, %(project_id)s, %(created_at)s, %(client_base_version)s, %(server_version)s,
                    %(updated_by)s, %(editor_name)s, %(summary)s
                )
                """,
                payload,
            )

    def _connect(self) -> Any:
        from psycopg import connect

        return connect(self.database_url, autocommit=True)

    def _row_to_snapshot(self, row: Any) -> ProjectWorkspaceSnapshot:
        payload = row[9]
        if isinstance(payload, str):
            payload = json.loads(payload)

        return ProjectWorkspaceSnapshot(
            project_id=row[0],
            updated_at=row[1],
            stage=row[2],
            progress=row[3],
            references_count=row[4],
            version=row[5],
            base_version=row[6],
            updated_by=row[7],
            editor_name=row[8],
            payload=payload,
        )

    def _row_to_conflict(self, row: Any) -> WorkspaceConflictRecord:
        return WorkspaceConflictRecord(
            id=row[0],
            project_id=row[1],
            created_at=row[2],
            client_base_version=row[3],
            server_version=row[4],
            updated_by=row[5],
            editor_name=row[6],
            summary=row[7],
        )


def build_workspace_store(database_url: str | None) -> WorkspaceStore:
    if database_url and database_url.startswith(("postgres://", "postgresql://")):
        return PostgresWorkspaceStore(database_url)
    return InMemoryWorkspaceStore()
