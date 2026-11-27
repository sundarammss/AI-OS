# Application Route Views & Page Controllers

## Overview
The `frontend/src/routes` package defines the primary route tree, layout document, and view controllers for the AI-OS user interface using TanStack Router. It provides role-scoped pages for student learning, peer networking, chat messaging, assignments and quizzes, study resource discovery, published End Semester risk estimates, and teacher management portals.

## Interface
- **Root Document & Shell**: `__root.tsx:Route` (HTML structure, theme script injection, and global `AuthGate`)
- **Public Entry Points**:
  - `index.tsx:Route` - Application landing page
  - `about.tsx:Route` - System architecture and platform overview
  - `login.tsx:Route` - Role-selected authentication portal (Student, Staff, Admin)
- **Application Pages**:
  - `dashboard.tsx:Route` - Risk overview, academic health indicators, and cohort analytics
  - `tasks.tsx:Route` - Tabbed view managing interactive quizzes and assignment submissions
  - `resources.tsx:Route` - Semantic study resource search, YouTube RAG import, and downloads
  - [Peer Matching](./peers.tsx) shows shared courses and terms, lets students send connection requests, and gives staff a view of existing connections.
  - `chat.tsx:Route` - Direct peer messaging, file attachments, and blocking controls
  - `forum.tsx:Route` - Discussion forum threads and reply interactions
  - `competitions.tsx:Route` - Extracurricular achievement logging and proof review
  - `portal.tsx:Route` - Teacher advisor operations (exam marks, attendance logging, course unit materials)
  - `quizzes.tsx:Route` - Convenience route redirecting to `/tasks`
- **Subdirectories**:
  - [Admin](./admin/README.md) - Administrative management for student profiles and teacher accounts

## Invariants
- Route authentication gate: `/` and `/about` are publicly viewable; all other routes mandate an authenticated session, redirecting unauthenticated visitors to `/login` [__root.tsx:AuthGate]
- Role authorization guards:
  - Chat is constrained to students only (`user.role === 'student'`) [chat.tsx:ChatPage]
  - Teacher portal requires role `'advisor'` [portal.tsx:Portal]
  - Admin dashboards require role `'admin'` [admin/dashboard.tsx]
- Route redirection: navigating to `/quizzes` immediately redirects to `/tasks` [quizzes.tsx:Route]
- Upload type & size limits: competition proof uploads validate against JPG, JPEG, and PDF formats under 5 MB [competitions.tsx]

## Side Effects
- REST network calls: queries and submits domain data through Axios to `/api/v1/*` endpoints [all page controllers]
- History navigation: performs programmatic client-side routing via TanStack Router `navigate` [__root.tsx, login.tsx, quizzes.tsx]
- Head script execution: executes inline `THEME_INIT_SCRIPT` before React hydration to configure theme classes [__root.tsx]

## Verification
- Run: `vitest run`
