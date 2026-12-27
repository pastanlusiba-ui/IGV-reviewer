# 2IGV Rebuild Plan

## Current Direction

We are rebuilding `2IGV` as:

- a native `SwiftUI` macOS app
- a `FastAPI` backend
- a `Python` AI worker layer

## Implementation Milestones

### Milestone 1: Foundation

- create monorepo structure
- create backend app skeleton
- create worker app skeleton
- create new macOS app skeleton
- define shared environment settings

### Milestone 2: Identity and Projects

- user auth
- project CRUD
- project membership and roles
- project dashboard in SwiftUI

### Milestone 3: Reference Library

- RIS/BIB upload
- reference parsing on backend
- reference listing in app
- local cache and sync queue

### Milestone 4: Screening

- title and abstract vote model
- screening list and detail UI
- conflict queue
- audit events

### Milestone 5: AI Automation

- job queue
- OpenAI provider adapter
- AI screening endpoint
- AI result persistence

### Milestone 6: Full Text

- PDF upload and storage
- full-text review model
- PDF viewer integration
- AI full-text job flow

### Milestone 7: Extraction and Reporting

- extraction form definitions
- extracted values
- synthesis notes
- report sections and export

## First Coding Tasks

1. scaffold repository folders
2. create database schema for users, projects, memberships, references, votes, and jobs
3. build `POST /v1/auth/login`, `GET /v1/me`, `GET /v1/projects`
4. build a SwiftUI app shell with login and project list

## Working Rule

Before we add advanced AI features, we should first have:

- authenticated users
- shared projects
- synchronized references
- a stable event model

That keeps the rebuild clean and prevents AI logic from being bolted onto unstable app foundations.
