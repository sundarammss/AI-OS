# Backend Application Kernel & Infrastructure

## Overview
The `backend` package houses the core server application, database migrations, operational data scripts, and business logic for AI-OS. It provides a FastAPI REST API backed by an asynchronous MySQL relational database, ChromaDB vector store, Celery task queue, and S3-compatible Garage object storage for document binaries.

### Storage Architecture & Configuration
Assignment submissions and uploaded study resources are stored in the S3-compatible Garage object storage service. MySQL retains relational metadata and `file_path` for legacy references, while `object_key`, `content_type`, and `size_bytes` store Garage metadata.

Configure these values in `backend/.env` (do not commit secrets):
```dotenv
GARAGE_ENDPOINT=http://127.0.0.1:3900
GARAGE_BUCKET=<existing-provisioned-bucket>
GARAGE_ACCESS_KEY=<Garage S3 key id>
GARAGE_SECRET_KEY=<Garage S3 secret>
GARAGE_REGION=garage
GARAGE_SECURE=false
GARAGE_VERIFY_TLS=true
```

## Interface
- **Application Entry Point**: `app: FastAPI`, `lifespan(app: FastAPI)`, `health() -> dict` [main.py]
- **Batch Student Seed CLI**: `build_student_records() -> list[dict]`, `run() -> None` [add_bulk_students.py]
- **Relational Schema**: [schema_mysql.sql](./schema_mysql.sql)
- **Subdirectories**:
  - [Alembic](./alembic/README.md) - Database schema migration versioning and environment runners
  - [App](./app/README.md) - Core domain kernel, authentication, ORM models, and ML intelligence engine
  - [Scripts](./scripts/README.md) - Operational data migration pipelines for Garage object storage

## Invariants
- Storage bucket availability: the application verifies configured Garage bucket existence on startup and will not implicitly create buckets or keys
- CORS origins: access is constrained to localhost development origins (`http://localhost:5173`, `http://127.0.0.1:5173`, `http://localhost:3000`, `http://127.0.0.1:3000`) with credentials enabled [main.py:app]
- Batch seed deduplication: student import queries existing emails in the database and skips existing records idempotently [add_bulk_students.py:run]

## Side Effects
- Database lifecycle on boot: executes `init_db()` and `seed_if_empty()` on application startup within `lifespan` context [main.py:lifespan]
- Database mutations: inserts demo and batch student accounts into MySQL [add_bulk_students.py:run]
- Network listeners: binds HTTP server on port 8000 handling incoming REST requests [main.py:app]

## Verification
- Run: `pytest`
