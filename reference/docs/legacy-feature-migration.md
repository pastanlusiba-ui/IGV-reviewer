# Legacy Feature Migration

This document tracks the functional gap between the legacy `2IGV` app in:

- `My Drive/Xcode/2IGV/2IGV.xcodeproj`

and the rebuilt app in:

- `My Drive/Applications/IGV Reviewer/2IGV/2IGV.xcodeproj`

## Current state

The rebuilt app currently provides:

- onboarding and AI connection management
- login shell
- project browser
- project dashboard
- settings infrastructure
- backend and worker scaffolding

The rebuilt app does **not yet** preserve the full legacy systematic-review workflow.

## Legacy workflow inventory

From the legacy app state machine in `ContentView.swift`, the old app includes:

1. authentication
2. user home / project home
3. profile settings
4. create project
5. project dashboard
6. project settings
7. searching stage
8. title and abstract screening
9. screening results
10. conflict resolution
11. full-text retrieval dashboard
12. full-text screening
13. full-text results
14. full-text conflict resolution
15. data extraction
16. extraction settings
17. synthesis
18. report writing / export

## High-value legacy capabilities to preserve

### Project and team management

- user home with project list
- create project flow
- profile editing
- project settings

### Searching and import

- search concept builder
- database search documentation
- RIS/BibTeX/EndNote/NBIB import
- reference sorting and expansion

### Title and abstract screening

- AI-assisted screening
- reviewer voting
- inclusion/exclusion criteria
- TAS results
- conflict resolution

### Full-text workflow

- automatic PDF retrieval attempts
- manual PDF attachment
- full-text screening
- full-text results and conflict handling
- PDF viewing

### Extraction to reporting

- extraction forms and settings
- synthesis stage
- report writing and export

## Rebuild strategy

We should not treat the legacy app as disposable. We should port the workflow into the new architecture in this order:

1. restore project creation and project settings
2. restore searching and reference import
3. restore title and abstract screening with criteria management
4. restore TAS results and conflict resolution
5. restore full-text retrieval and PDF attachment
6. restore full-text screening and conflict handling
7. restore data extraction and extraction settings
8. restore synthesis
9. restore report writing and export
10. replace legacy mock AI behavior with the new provider-backed architecture

## Immediate rule

From this point forward, new rebuild work should preserve or replace an old capability before the old capability is considered removed.
