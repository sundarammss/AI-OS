# Celery Background Tasks & Processing Pipelines

## Overview
The `backend/app/tasks` package implements asynchronous background workers using Celery. It encapsulates long-running operations including periodic Collaborative Interaction Score (CIS) graph recomputations, study resource vector indexing with automatic document chunking and retry backoff, and asynchronous YouTube playlist/video transcript extraction.

## Interface
- `compute_cis_scores(self) -> dict` [cis_tasks.py:compute_cis_scores]
- `UPLOAD_DIR: Path` [resource_tasks.py:UPLOAD_DIR]
- `MAX_EMBEDDING_CHARS: int = 15000` [resource_tasks.py:MAX_EMBEDDING_CHARS]
- `YOUTUBE_VIDEO_QUEUE: str = "youtube.video"` [resource_tasks.py:YOUTUBE_VIDEO_QUEUE]
- `process_resource_index_task(self, resource_id: int) -> dict[str, Any]` [resource_tasks.py:process_resource_index_task]
- `process_youtube_import_task(self, url: str, subject: str | None = None, languages: list[str] | None = None) -> dict[str, Any]` [resource_tasks.py:process_youtube_import_task]
- `process_youtube_video_task(self, video: dict[str, str], subject: str | None = None, languages: list[str] | None = None, resource_id: int | None = None) -> dict[str, Any]` [resource_tasks.py:process_youtube_video_task]

## Invariants
- Database session cleanup: database session `db` is guaranteed closed in a `finally` block [cis_tasks.py:compute_cis_scores]
- Missing entity guard: indexing task returns `{'status': 'missing'}` if the resource record cannot be loaded from the database [resource_tasks.py:process_resource_index_task]
- Missing binary guard: returns `{'status': 'missing_file'}` if `object_key` is absent and the file path does not exist on disk [resource_tasks.py:process_resource_index_task]
- Disk cleanup guarantee: temporary files created for remote downloads are deleted in a `finally` block via `temporary_path.unlink(missing_ok=True)` [resource_tasks.py:process_resource_index_task]
- Embedding length ceiling: document text is truncated at `MAX_EMBEDDING_CHARS` (15,000 characters) [resource_tasks.py:process_resource_index_task]
- Resilient indexing backoff: retries progressively smaller document windows (full length, 8,000 chars, 3,000 chars) with sleep backoff `0.4 * attempt` [resource_tasks.py:process_resource_index_task]
- Video task timeout ceiling: bounded by `soft_time_limit=300` and `time_limit=360` [resource_tasks.py:process_youtube_video_task]
- Time limit handling: catches `SoftTimeLimitExceeded` and maps to a failed status dictionary without crashing worker process [resource_tasks.py:process_youtube_video_task]

## Side Effects
- Persists computed CIS scores to database and disposes session [cis_tasks.py:compute_cis_scores]
- Downloads object storage content to temporary local disk files [resource_tasks.py:process_resource_index_task]
- Unlinks temporary files from the filesystem [resource_tasks.py:process_resource_index_task]
- Inserts or updates vector embeddings in ChromaDB persistent collection [resource_tasks.py:process_resource_index_task]
- Enqueues asynchronous Celery task payloads onto queue `youtube.video` via `apply_async` [resource_tasks.py:process_youtube_import_task]
- Fetches remote YouTube transcripts and metadata [resource_tasks.py:process_youtube_video_task]

## Verification
- Run: `pytest`
