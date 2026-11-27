# Core Application Architecture & Domain Engine

## Overview
The `backend/app` package serves as the foundational application core for AI-OS. It encapsulates database connectivity and connection pooling for MySQL, declarative relational ORM models, cryptographic password hashing and verification, role-based access control (RBAC), simulated predictive intelligence and counterfactual what-if analytics, Celery worker queue configuration with periodic beat schedules, and automatic database seed workflows.

## Interface
- **Database Engine & Lifecycles**: `engine`, `async_session`, `Base`, `get_db() -> AsyncSession`, `init_db() -> None` [database.py]
- **Authentication & Cryptography**: `hash_password(password: str) -> str`, `verify_password(password: str, stored: str) -> bool` [security.py]
- **Role-Based Access Control**: `require_role(minimum_role: str)` [rbac.py]
- **Predictive ML Simulation**: `compute_academic_health(student_id) -> float`, `compute_risk_probability(student_id) -> float`, `classify_burnout(student_id) -> str`, `generate_shap_explanation(student_id) -> list[ShapFeature]`, `recommend_interventions(student_id) -> list[str]`, `what_if_projection(...) -> dict`, `peer_synergy_match(...) -> list[PeerMatch]` [ml_engine.py]
- **Celery Application**: `celery_app` instance with explicit queues and beat schedule [celery_app.py]
- **Database Seeding**: `seed_if_empty(db: AsyncSession) -> None` [seed.py]
- **Subdirectories**:
  - [ChromaDB Integration](./chroma/README.md) - Persistent vector database client and collection management
  - [ML Engine](./ml/README.md) - Collaborative Interaction Score (CIS) graph machine learning
  - [Routers](./routers/README.md) - FastAPI REST API routing endpoints
  - [Schemas](./schemas/README.md) - Pydantic request and response models
  - [Services](./services/README.md) - S3 object storage, embeddings, file parsing, and task queueing
  - [Tasks](./tasks/README.md) - Celery background execution tasks and periodic jobs

## Invariants
- Hierarchical role access: callers must meet minimum role levels (`student`: 1, `advisor`: 2, `admin`: 3); requests below the threshold raise HTTP 403 Forbidden [rbac.py:require_role]
- Cryptographic password standard: passwords are salted with 32 random bytes and hashed using PBKDF2-HMAC-SHA256 with 260,000 iterations; verification is constant-time via `secrets.compare_digest` [security.py:hash_password, security.py:verify_password]
- Deterministic ML projections: predictive scores, burnout categories, and SHAP explanations are deterministically generated from SHA-256 hashes of student IDs [ml_engine.py:_seed]
- Celery queue segregation: worker tasks are routed to discrete queues (`resource.default`, `resource.index`, `youtube.import`, `youtube.video`) with CIS recalculation scheduled every 6 hours via crontab [celery_app.py]

## Side Effects
- Database connection lifecycle: maintains persistent async and sync SQLAlchemy connection pools against MySQL [database.py]
- Schema initialization & alteration: creates missing tables via `Base.metadata.create_all` and conditionally adds object storage columns via DDL `ALTER TABLE` [database.py:init_db]
- Celery broker connectivity: binds to Redis broker/backend specified by `REDIS_URL` [celery_app.py]
- Demo data creation: populates initial students, teachers, admins, courses, and enrollments upon empty startup [seed.py:seed_if_empty]

## Verification
- Run: `pytest`
