# Core Application Architecture & Domain Engine

## Overview
The `backend/app` package defines the MySQL models and connections, authentication, authorization, Celery workers, and startup seeding. It also serves published academic risk estimates from logistic regression.

## Interface
- **Database Engine & Lifecycles**: `engine`, `async_session`, `Base`, `get_db() -> AsyncSession`, `init_db() -> None` [database.py]
- **Authentication & Cryptography**: `hash_password(password: str) -> str`, `verify_password(password: str, stored: str) -> bool` [security.py]
- **Role-Based Access Control**: `require_role(minimum_role: str)` [rbac.py]
- **Celery Application**: `celery_app` instance with explicit queues [celery_app.py]
- **Database Seeding**: `seed_if_empty(db: AsyncSession) -> None` [seed.py]
- **Subdirectories**:
  - [ChromaDB Integration](./chroma/README.md) - Persistent vector database client and collection management
  - [Academic risk](./ml/README.md)
  - [Routers](./routers/README.md) - FastAPI REST API routing endpoints
  - [Schemas](./schemas/README.md) - Pydantic request and response models
  - [Services](./services/README.md) - S3 object storage, embeddings, file parsing, and task queueing
  - [Tasks](./tasks/README.md) - Celery background execution tasks and periodic jobs

## Invariants
- Hierarchical role access: callers must meet minimum role levels (`student`: 1, `advisor`: 2, `admin`: 3); requests below the threshold raise HTTP 403 Forbidden [rbac.py:require_role]
- Cryptographic password standard: passwords are salted with 32 random bytes and hashed using PBKDF2-HMAC-SHA256 with 260,000 iterations; verification is constant-time via `secrets.compare_digest` [security.py:hash_password, security.py:verify_password]
- The dashboards read the latest published academic risk estimate for each student. [academic_risk.py](./services/academic_risk.py)
- Celery queue segregation: worker tasks are routed to discrete queues (`resource.default`, `resource.index`, `youtube.import`, `youtube.video`) [celery_app.py]

## Side Effects
- Database connection lifecycle: maintains persistent async and sync SQLAlchemy connection pools against MySQL [database.py]
- Schema initialization & alteration: creates missing tables via `Base.metadata.create_all` and conditionally adds object storage columns via DDL `ALTER TABLE` [database.py:init_db]
- Celery broker connectivity: binds to Redis broker/backend specified by `REDIS_URL` [celery_app.py]
- Demo data creation: populates initial students, teachers, admins, courses, and enrollments upon empty startup [seed.py:seed_if_empty]

## Verification
- Run: `pytest`
