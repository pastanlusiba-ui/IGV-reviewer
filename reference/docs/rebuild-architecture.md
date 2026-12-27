# 2IGV Rebuild Architecture

## Goal

Rebuild `2IGV` as a native macOS desktop app with:

- internet connectivity for AI-assisted workflows
- secure multi-user collaboration and synchronization
- background automation for screening, extraction, synthesis, and reporting
- a backend that keeps AI keys and shared project state off the client

## Recommended Stack

### Client

- `SwiftUI` macOS app
- `PDFKit` for full-text viewing and annotation
- `URLSession` for API and file transfer
- local `SQLite` cache for offline-first behavior

### Cloud

- `FastAPI` backend
- `PostgreSQL` for shared application data
- `Redis` for jobs, cache, and pub/sub
- `S3-compatible storage` for PDFs, RIS files, exports, and extracted artifacts
- `WebSocket` or managed realtime for collaborative updates

### AI Layer

- Python worker processes
- `OpenAI Responses API` as first provider
- provider adapter layer for Anthropic, Gemini, Perplexity, and future models

## System Diagram

```mermaid
flowchart LR
    A["SwiftUI macOS App"] --> B["FastAPI API"]
    A --> C["Realtime Channel"]
    B --> D["PostgreSQL"]
    B --> E["Object Storage"]
    B --> F["Redis"]
    B --> G["AI Worker"]
    G --> H["OpenAI / Other AI APIs"]
    C --> B
```

## Architectural Principle

Keep the desktop app responsible for user experience, local files, and local cache.
Keep the backend responsible for shared truth, permissions, synchronization, and all AI calls.

This gives us:

- a strong native desktop UX
- secure handling of API keys
- reliable shared collaboration
- room for long-running jobs and auditability

## Core Domains

### Identity and Access

- users
- teams
- project memberships
- role-based permissions

### Review Workflow

- projects
- search concepts and strategies
- reference imports
- title and abstract screening
- full-text retrieval and screening
- extraction forms and extracted values
- synthesis notes
- report sections and exports

### Automation

- AI jobs
- model outputs
- confidence and validation metadata
- retry history
- audit trail

## High-Level Client Modules

### `AppCore`

- app bootstrap
- environment configuration
- auth state
- dependency container

### `Networking`

- REST client
- WebSocket client
- upload/download client

### `Persistence`

- local SQLite store
- sync queue
- cached attachments metadata

### `Features/Auth`

- sign in
- sign up
- session restore

### `Features/Projects`

- project list
- collaborator management
- dashboard

### `Features/Search`

- RIS/BIB import
- search strategy editor
- reference library

### `Features/Screening`

- title and abstract screening
- conflict resolution
- voting UI

### `Features/FullText`

- PDF retrieval
- PDF viewer
- full-text screening

### `Features/Extraction`

- dynamic extraction forms
- quality assessment
- evidence snippets

### `Features/Synthesis`

- variable synthesis editor
- AI-assisted summaries

### `Features/Reporting`

- report drafting
- export workflows

## High-Level Backend Modules

### `api/auth`

- login
- refresh
- profile

### `api/projects`

- create/update/archive projects
- list collaborators
- invite users

### `api/references`

- import reference batches
- list references
- update metadata

### `api/screening`

- create votes
- resolve conflicts
- trigger AI screening jobs

### `api/full_text`

- register PDFs
- create retrieval jobs
- update full-text decisions

### `api/extraction`

- form definitions
- extracted values
- QA values

### `api/synthesis`

- field summaries
- generated drafts

### `api/reporting`

- section content
- export jobs

### `api/sync`

- changes feed
- event replay
- websocket session hooks

### `workers`

- AI screening
- document parsing
- PDF/OCR tasks
- synthesis generation
- report drafting assistance

## Data Model

### Main Tables

- `users`
- `teams`
- `team_memberships`
- `projects`
- `project_memberships`
- `search_concepts`
- `database_searches`
- `reference_import_batches`
- `references`
- `reference_files`
- `screening_votes`
- `screening_resolutions`
- `full_text_reviews`
- `extraction_forms`
- `extraction_fields`
- `extraction_values`
- `quality_assessments`
- `synthesis_notes`
- `report_sections`
- `jobs`
- `job_attempts`
- `ai_outputs`
- `activity_events`

### Important Relationships

- one team has many projects
- one project has many collaborators
- one project has many references
- one reference has many votes
- one reference has zero or one final resolution per stage
- one project has one active extraction form definition
- one reference has many extracted values
- one project has many report sections

## Multi-User Sync Model

Use the backend as the source of truth.

### Sync Flow

1. Client writes local intent to SQLite.
2. Sync engine sends mutation to API.
3. API persists change and emits event.
4. Other connected clients receive event and update local state.
5. Failed mutations remain queued for retry.

### Sync Rules

- last-write-wins for simple text fields
- explicit server resolution for screening decisions
- append-only audit log for decisions and AI outputs
- immutable job records once completed

## AI Integration Model

The desktop app should never call provider APIs directly for shared production workflows.

### Why

- API keys remain private
- prompts can evolve without shipping a new app
- jobs can be retried and audited
- outputs can be validated before reaching collaborators

### Provider Adapter Interface

Each provider should implement:

- `screen_title_abstract`
- `screen_full_text`
- `extract_structured_fields`
- `summarize_variable`
- `draft_report_section`

### Job Lifecycle

1. App requests automation.
2. API creates `job`.
3. Worker claims job from queue.
4. Worker calls provider adapter.
5. Worker validates output against schema.
6. Worker stores result and emits sync event.

## Suggested API Surface

### Auth

- `POST /v1/auth/login`
- `POST /v1/auth/refresh`
- `GET /v1/me`

### Projects

- `GET /v1/projects`
- `POST /v1/projects`
- `GET /v1/projects/{project_id}`
- `PATCH /v1/projects/{project_id}`
- `POST /v1/projects/{project_id}/members`

### References

- `POST /v1/projects/{project_id}/imports`
- `GET /v1/projects/{project_id}/references`
- `PATCH /v1/references/{reference_id}`

### Screening

- `POST /v1/references/{reference_id}/votes`
- `POST /v1/references/{reference_id}/resolve`
- `POST /v1/projects/{project_id}/jobs/ta-screening`

### Full Text

- `POST /v1/references/{reference_id}/files`
- `POST /v1/projects/{project_id}/jobs/full-text-retrieval`
- `POST /v1/projects/{project_id}/jobs/full-text-screening`

### Extraction

- `GET /v1/projects/{project_id}/extraction-form`
- `PATCH /v1/projects/{project_id}/extraction-form`
- `PUT /v1/references/{reference_id}/extraction-values`

### Synthesis and Reporting

- `POST /v1/projects/{project_id}/jobs/synthesis`
- `PUT /v1/projects/{project_id}/report-sections/{section_key}`
- `POST /v1/projects/{project_id}/jobs/export-report`

### Realtime

- `GET /v1/sync/events?cursor=...`
- `GET /v1/ws`

## Local SQLite Cache

The macOS app should cache:

- session metadata
- project summaries
- reference lists
- screening decisions
- extraction values
- file manifests
- pending local mutations

It should not store provider API keys.

## Security Model

### Client

- enable outgoing network access in macOS sandbox
- use secure token storage in Keychain
- use security-scoped bookmarks for user-selected files if needed

### Backend

- store provider keys only on server
- sign file upload URLs
- enforce project-level access control
- log decision changes and AI job execution

## MVP Scope

### Phase 1

- auth
- projects and collaborators
- reference import
- title and abstract screening
- basic sync

### Phase 2

- PDF upload and retrieval
- full-text screening
- AI-assisted title and abstract screening

### Phase 3

- extraction forms
- evidence snippets
- synthesis
- report drafting and export

## First Build Order

1. Define database schema and API contracts
2. Build FastAPI auth and project APIs
3. Build Swift app shell with auth and project list
4. Add reference import and sync
5. Add screening workflow
6. Add AI job infrastructure
7. Add full-text flow
8. Add extraction, synthesis, and reporting

## Recommended Repository Shape

```text
2igv/
  apps/
    macos-client/
    api/
    worker/
  packages/
    schemas/
    prompt-templates/
    shared-test-data/
  infra/
    docker/
    migrations/
  docs/
    rebuild-architecture.md
```

## Decision Summary

The rebuild should use:

- `SwiftUI` for the desktop app
- `FastAPI` for backend APIs
- `Postgres` for shared data
- `Redis` for jobs and realtime glue
- `S3-compatible storage` for files
- `Python workers` for AI automation

This is the best fit for a desktop app that needs internet connectivity, AI workflows, and real collaboration.
