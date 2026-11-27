# AI-OS (Academic Intelligence Operating System) Blueprint

## System Overview
AI-OS (developed for the SDG Hackathon finals) is an institutional platform designed to shift academic ecosystems from reactive grading to proactive student success. Combining Academic Digital Twins, explainable AI (SHAP attributions), collaborative network analytics (Collaborative Interaction Score / CIS), and adaptive interventions, the platform identifies academic risk weeks before it manifests and enables proactive advisor and peer support.

The system architecture separates concerns into a high-performance Python/FastAPI backend kernel and a responsive React 19 / TanStack single-page frontend.

## Subdirectories & System Boundaries
- **[Backend](./backend/README.md)**: FastAPI REST API service, SQLAlchemy asynchronous ORM, Alembic schema migrations, ChromaDB vector indexing, Celery background tasks, and Garage S3 object storage integration.
- **[Frontend](./frontend/README.md)**: TanStack Start / Vite React client application, file-based routing controllers, Zustand authentication persistence, and Tailwind CSS design system.

## Global Invariants
- **Role-Based Access Boundaries**: User identity and role claims (`student`, `advisor`, `admin`) are injected via Axios client request headers (`X-User-Role`, `X-User-Id`) and strictly verified by backend RBAC middleware (`require_role`) across all sensitive API routes.
- **Department-Scoped Data Isolation**: Students, advisors, and curricular materials are partitioned by academic department. Students only access courses, quizzes, and assignments matching their registered department; advisors are restricted to their assigned department cohort.
- **Document Storage & File Integrity**: Binary files (assignment submissions, course unit materials, study resources) are decoupled from the relational database and stored in S3-compatible Garage storage using randomized collision-resistant keys with SHA-256 verification.
- **Network Graph Metric Normalization**: Collaborative Interaction Scores (CIS) model forum discussions, peer chats, and assignment help as a directed graph, computing PageRank and degree centralities bounded in range `[0.0, 100.0]`.
- **Idempotency & Reversibility**: Database migrations via Alembic provide reversible `upgrade()` and `downgrade()` transitions; operational scripts and seed routines verify existing records before inserting to prevent duplication.

## Global Side Effects
- **MySQL Relational Database**: Persistent transactional storage for students, teachers, admins, courses, quizzes, assignments, exam marks, and attendance logs.
- **Garage S3 Object Storage**: Remote binary storage for uploaded assignment submissions, course unit notes, and learning resources.
- **ChromaDB Vector Store**: Persistent local vector collection (`study_resources`) used for semantic document search and YouTube transcript retrieval.
- **Redis & Celery Task Queue**: Background workers executing asynchronous resource embedding tasks, YouTube transcript ingestion, and periodic 6-hour CIS score graph recomputations.
- **Client Browser LocalStorage**: Persists active session tokens under `'aios-auth'`, sidebar toggle state under `'aios-sidebar-collapsed'`, and color mode under `'theme'`.

## System Verification
- **Backend Verification**: Run `pytest` within `backend/`
- **Frontend Verification**: Run `vitest run` within `frontend/`
