# 2IGV Rebuild

This workspace now contains the rebuild foundation for `2IGV`.

## Structure

- `2IGV/` native macOS SwiftUI client
- `apps/api/` FastAPI backend
- `apps/worker/` AI worker foundation
- `packages/schemas/` shared contract notes
- `docs/` architecture and planning documents

## Current Status

- macOS client: runnable shell with auth, project browser, dashboard, team view, and automation overview
- API: scaffolded v1 app with auth, project, and health endpoints
- worker: scaffolded provider adapter and mock job runner

## Local Setup

### Python services

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ./apps/api -e ./apps/worker
export IGV_DATABASE_URL='postgresql://USER:PASSWORD@localhost:5432/igv_reviewer'
uvicorn apps.api.app.main:app --reload --port 8787
```

In another terminal:

```bash
source .venv/bin/activate
python3 -m worker.main
```

### macOS client

```bash
xcodebuild -project 2IGV/2IGV.xcodeproj -scheme 2IGV -configuration Debug -destination 'platform=macOS' -derivedDataPath /tmp/igv_rebuild_derived build
```

## Next Build Step

We can now move from scaffolding into the first production slice:

1. database models and migrations
2. real auth and persistence
3. live client sync
4. AI job execution

## Shared Sync Setup

To enable persistent multi-user sync and project ownership, set `IGV_DATABASE_URL` before starting the API:

```bash
export IGV_DATABASE_URL='postgresql://USER:PASSWORD@localhost:5432/igv_reviewer'
uvicorn apps.api.app.main:app --reload --port 8787
```

When `IGV_DATABASE_URL` is present, the API will create Postgres tables for:

- `users`
- `projects`
- `project_members`
- `workspace_snapshots`
- `workspace_conflicts`

## Live Sync Check

Once Postgres is running, a basic two-user sync check is:

1. Sign in from one app instance with `reviewer1@example.com`
2. Sign in from another app instance with `reviewer2@example.com`
3. Open the same project
4. Edit and save from the first instance
5. Edit the same workspace from the second instance
6. Confirm the second instance shows the shared-change review flow instead of silently overwriting
