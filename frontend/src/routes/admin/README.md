# Admin Route Controllers & Management Dashboards

## Overview
The `frontend/src/routes/admin` directory provides TanStack Router file-based route definitions and administrative management views for AI-OS. It handles administrative staff administration, student profile management, department/section filtering, and teacher account creation.

## Interface
- `dashboard.tsx:Route` [dashboard.tsx:Route]
- `students.$studentId.tsx:Route` [students.$studentId.tsx:Route]
- `teachers.$teacherId.tsx:Route` [teachers.$teacherId.tsx:Route]
- `teachers.tsx:Route` [teachers.tsx:Route]

## Invariants
- Admin authentication enforcement: user must be authenticated with role `'admin'`; otherwise redirection occurs via `navigate({ to: '/' })` [dashboard.tsx, students.$studentId.tsx, teachers.$teacherId.tsx, teachers.tsx]
- Student form validation: `first_name`, `last_name`, and `email` must be non-empty trimmed strings [dashboard.tsx:handleAddStudent, students.$studentId.tsx:handleSave]
- Cascade reset: modifying selected department resets form `section` to an empty string [dashboard.tsx:handleFormChange]
- Teacher form validation: `first_name`, `last_name`, `email`, and `password` must be non-empty trimmed strings [teachers.tsx:handleAddTeacher, teachers.$teacherId.tsx:handleSave]
- Route nesting: when `isChildRoute` is true (child route match active), renders `<Outlet />` instead of the root teacher listing [teachers.tsx:AdminTeachers]

## Side Effects
- Queries administrative data: `GET /api/v1/students/`, `GET /api/v1/students/${studentId}`, `GET /api/v1/teachers/`, `GET /api/v1/teachers/${teacherId}` [dashboard.tsx, students.$studentId.tsx, teachers.tsx, teachers.$teacherId.tsx]
- Mutates academic records: `POST /api/v1/students/`, `PATCH /api/v1/students/${studentId}`, `POST /api/v1/teachers/`, `PATCH /api/v1/teachers/${teacherId}` [dashboard.tsx, students.$studentId.tsx, teachers.tsx, teachers.$teacherId.tsx]
- Triggers browser history navigation via `navigate({ to: '/' })` upon authorization check failure [dashboard.tsx, students.$studentId.tsx, teachers.tsx, teachers.$teacherId.tsx]

## Verification
- Run: `vitest run`
