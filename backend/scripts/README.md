# Backend Operational and Migration Scripts

## Overview
The `backend/scripts` package provides operational utilities and data migration pipelines for the AI-OS platform. Its primary function is maintaining data consistency during architectural transitions—specifically managing the migration of local file storage (`backend/uploads/`) to S3-compatible Garage object storage while maintaining complete relational integrity with MySQL records.

## Interface
- `migrate_records(model, category: str, directory: Path, *, skip_youtube: bool = False) -> tuple[int, int]` [migrate_documents.py:migrate_records]
- `main() -> int` [migrate_documents.py:main]
- `UPLOAD_ROOT: Path` [migrate_documents.py:UPLOAD_ROOT]
- `logger: logging.Logger` [migrate_documents.py:logger]

## Invariants
- Local file path must resolve within the base directory: `resolved.relative_to(directory.resolve())` [migrate_documents.py:migrate_records]
- Assignment submission objects enforce `.pdf` extension: `if category == 'assignment_submissions': suffix = '.pdf'` [migrate_documents.py:migrate_records]
- Uploaded object must match local source size and SHA-256 digest or raises `RuntimeError('object size or SHA-256 verification failed')` [migrate_documents.py:migrate_records]
- Records with `row.file_type == 'youtube'` are skipped when `skip_youtube` is True [migrate_documents.py:migrate_records]
- Legacy file missing and not already present in object storage leaves metadata unchanged and increments failure count [migrate_documents.py:migrate_records]
- Returns exit code 2 on StorageError, exit code 1 if any record failed, and 0 on complete success [migrate_documents.py:main]
- Database engine is always disposed in finally block: `await engine.dispose()` [migrate_documents.py:main]

## Side Effects
- Uploads file content to remote object storage via `storage.upload_file` under key format `migrated/{category}/{id}{suffix}` [migrate_documents.py:migrate_records]
- Updates database row attributes (`object_key`, `size_bytes`, `original_filename`, `content_type`) and commits per row via `await db.commit()` [migrate_documents.py:migrate_records]
- Rolls back database transaction on row migration failure via `await db.rollback()` [migrate_documents.py:migrate_records]
- Disposes SQLAlchemy async database engine via `await engine.dispose()` [migrate_documents.py:main]
- Emits log records to logger and prints migration results to stdout [migrate_documents.py:main]
- Exits the Python runtime process via `raise SystemExit(asyncio.run(main()))` [migrate_documents.py:__main__]

## Verification
- Run: `pytest`
