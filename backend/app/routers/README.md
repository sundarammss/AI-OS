# FastAPI Route Handlers & REST Endpoints

## Overview
The `backend/app/routers` package defines the complete HTTP API routing surface for AI-OS. It exposes authenticated REST endpoints organized by domain functional areas: identity management, academic courses, assignments with document submissions, attendance logging, peer collaboration and real-time chat, forum discussions, quizzes, study resources with vector search, student intelligence and risk simulation, and Collaborative Interaction Score (CIS) metrics.

## Interface
- **Assignments**: `list_assignments`, `create_assignment`, `delete_assignment`, `submit_assignment`, `my_submission`, `list_submissions`, `get_submission_file`, `approve_submission` [assignments.py]
- **Attendance**: `get_department_students`, `get_department_batches`, `submit_attendance`, `list_attendance` [attendance.py]
- **Authentication**: `login`, `login_student`, `login_staff`, `login_admin`, `get_me`, `change_password`, `get_student_notifications`, `mark_student_notifications_seen` [auth.py]
- **Peer Chat & Networking**: `send_peer_request`, `get_incoming_requests`, `get_outgoing_requests`, `accept_peer_request`, `reject_peer_request`, `list_conversations`, `get_messages`, `send_message`, `download_chat_attachment`, `block_peer`, `unblock_peer`, `list_blocked_peers`, `list_peer_connections` [chat.py]
- **CIS Engine**: `get_scores`, `get_student_score`, `get_department_scores`, `refresh_scores` [cis.py]
- **Competitions**: `submit_competition`, `get_my_competitions`, `get_proof_file`, `list_competitions`, `approve_competition`, `reject_competition` [competitions.py]
- **Courses**: `create_course`, `list_courses`, `create_department_course`, `list_teacher_department_courses`, `list_student_courses`, `download_department_course_unit` [courses.py]
- **Dashboard & Streaks**: `my_streak`, `dashboard_summary` [dashboard.py]
- **Exam Marks**: `create_exam_mark`, `list_exam_marks`, `update_exam_mark`, `delete_exam_mark` [exam_marks.py]
- **Forum**: `list_posts`, `get_post`, `create_post`, `create_reply` [forum.py]
- **Student Intelligence**: `get_risk_profile`, `what_if_simulator`, `get_peer_matches`, `get_interventions` [intelligence.py]
- **Quizzes**: `list_quizzes`, `get_quiz`, `get_quiz_with_answers`, `create_quiz`, `toggle_quiz`, `submit_quiz`, `list_attempts`, `my_attempts` [quiz.py]
- **Study Resources**: `upload_resource`, `list_my_resources`, `list_resources_by_subject`, `search_resources`, `import_youtube_resource`, `download_resource`, `delete_resource` [resources.py]
- **Students & Teachers**: `create_student`, `list_students`, `get_student`, `update_student`, `create_teacher`, `list_teachers`, `get_teacher`, `update_teacher` [students.py, teachers.py]

## Invariants
- Department-level scoping: students access only courses, quizzes, and assignments matching their registered department; teacher queries are strictly bounded to their assigned department [assignments.py, courses.py, dashboard.py, quiz.py, students.py]
- Ownership authorization: mutating or deleting assignments, quizzes, and resources requires `auth['id']` to match the entity's creator or teacher ID (raises HTTP 403) [assignments.py, courses.py, quiz.py, resources.py]
- Single submission policy: assignments permit only one active submission per student; duplicate submission attempts raise HTTP 400 [assignments.py]
- Peer block enforcement: sending peer requests or chat messages is strictly disallowed if a `PeerBlock` exists in either direction between participants (raises HTTP 403) [chat.py]
- File validation constraints:
  - Assignments: `.pdf` only, maximum 10 MB [assignments.py]
  - Competitions: `.jpg`, `.jpeg`, `.pdf`, maximum 5 MB [competitions.py]
  - Course notes: exactly 5 unit files (`.pdf`, `.doc`, `.docx`), maximum 15 MB each [courses.py]
  - Chat attachments: `.pdf`, `.docx`, `.doc`, maximum 10 MB [chat.py]
  - Study resources: `.pdf`, `.docx`, `.txt`, maximum 20 MB [resources.py]
- Path traversal guard: all file download endpoints verify that resolved paths reside strictly within designated upload roots [assignments.py, chat.py, competitions.py, courses.py]
- Search query threshold: study resource queries enforce minimum search length of 2 characters and `1 <= top_k <= 20` [resources.py]

## Side Effects
- Relational database operations: creates, updates, and deletes records in MySQL across all application domain tables and commits active transactions [assignments.py, attendance.py, auth.py, chat.py, competitions.py, courses.py, exam_marks.py, forum.py, intelligence.py, quiz.py, resources.py, students.py, teachers.py]
- Storage mutations: writes file binaries to local directories (`uploads/*`) and uploads documents to Garage S3 object storage [assignments.py, chat.py, competitions.py, courses.py, resources.py]
- Asynchronous task dispatch: triggers Celery worker tasks for CIS score recalculation (`compute_cis_scores`), resource embedding pipelines, and YouTube transcript imports [cis.py, resources.py]
- Gamification updates: modifies student study streaks via `mark_study_activity` upon submission of assignments, quizzes, or resource downloads [assignments.py, quiz.py, resources.py]
- Vector store cleanup: deletes vector embeddings from ChromaDB upon study resource deletion [resources.py]

## Verification
- Run: `pytest`
