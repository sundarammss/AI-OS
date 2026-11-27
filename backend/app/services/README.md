# Core Backend Services & External Integrations

## Overview
The `backend/app/services` package implements foundational domain services, external system integrations, and background pipeline dispatchers for AI-OS. It encapsulates vector embeddings management via ChromaDB, multi-format text extraction (PDF, DOCX, TXT), S3-compatible Garage object storage abstraction with collision-resistant key generation, Celery background queue dispatchers, study streak gamification calculations, and YouTube playlist/video transcript extraction with semantic chunking.

## Interface
- **Peer Matching** recommends up to five classmates based on distinct courses shared in the same recorded term. Each suggestion includes the matching course codes, titles, and terms. Candidates with equal course counts are ordered by student ID. Blocks, pending or accepted requests, and existing conversations exclude the pair in either direction. [peer_matching.py](./peer_matching.py)
- **Vector Embedding Service**: `index_study_resource(resource_id, document, metadata)`, `remove_study_resource(resource_id)`, `semantic_search_resources(query, top_k=8, subject=None) -> list[dict]` [embedding_service.py]
- **Document Text Extractor**: `extract_text_from_file(file_path: str | Path) -> str` [file_parser.py]
- **Object Storage Service**: `ObjectStorage`, `generate_object_key(prefix, original_filename, suffix) -> str`, `content_disposition(filename: str) -> str`, `stream_reader(response, chunk_size=65536)`, `get_storage() -> ObjectStorage`, `build_storage_from_env() -> ObjectStorage` [object_storage.py]
- **Task Queue Dispatchers**: `queue_resource_processing(resource_id: int) -> str`, `queue_youtube_import(url, subject, languages) -> str`, `queue_youtube_video_processing(video_id, title, original_url, subject, languages, resource_id) -> str` [resource_processing.py]
- **Study Streak Gamification**: `mark_study_activity(db: AsyncSession, student_id: int, *, commit: bool = True) -> StudyStreak`, `get_student_streak(db: AsyncSession, student_id: int) -> StudyStreak` [streak_service.py]
- **YouTube Ingestion & RAG Pipeline**: `VideoEntry`, `parse_youtube_url(url: str) -> list[VideoEntry]`, `fetch_transcript(video_id: str, languages=None) -> list[dict]`, `chunk_transcript(transcript, target_words=180, min_words=140, max_words=240, max_span_seconds=180) -> list[dict]`, `upsert_to_chroma(video_id, original_url, title, chunks, subject, resource_id) -> int`, `ingest_youtube_url(url, subject, languages) -> dict`, `ingest_youtube_video(video, subject, languages, resource_id) -> dict` [youtube_rag.py]

## Invariants
- Supported file parsing formats: supports strictly `.pdf` via `pypdf.PdfReader`, `.docx` via `docx.Document`, and `.txt` via UTF-8 text read; raises `ValueError` for any unsupported extensions [file_parser.py:extract_text_from_file]
- Collision-resistant object keys: client filenames are never preserved verbatim on storage; keys strictly follow `{prefix}/{uuid.uuid4().hex}{sanitized_ext}` [object_storage.py:generate_object_key]
- S3 bucket verification: validates existence of configured bucket at initialization without implicit creation via `verify_bucket` [object_storage.py:verify_bucket]
- Queue routing constraints: tasks are strictly dispatched to dedicated queues (`"resource.index"`, `"youtube.import"`, `"youtube.video"`) [resource_processing.py]
- Daily streak state transition: consecutive UTC calendar days increment `current_streak`; gaps exceeding 1 day reset `current_streak` to 1; `longest_streak` tracks the historical maximum [streak_service.py:mark_study_activity]
- Transcript chunk boundaries: chunks are bounded between 140 and 240 words (target 180 words) or max 180 seconds temporal span, capped at `MAX_CHUNKS_PER_VIDEO` (40) [youtube_rag.py:chunk_transcript]

## Side Effects
- Remote object storage I/O: uploads, streams, stats, and deletes file binaries in Garage S3 bucket using MinIO SDK [object_storage.py:ObjectStorage]
- Vector database mutations: upserts and deletes document vectors and metadata in ChromaDB collection [embedding_service.py, youtube_rag.py]
- Task broker dispatch: calls `apply_async` against Celery broker, re-raising broker failures as `RuntimeError` [resource_processing.py]
- Database transactions: persists and commits `StudyStreak` records to MySQL [streak_service.py:mark_study_activity]
- Network requests: queries YouTube video metadata via `yt-dlp` and transcript tracks via `YouTubeTranscriptApi` [youtube_rag.py]

## Verification
- Run: `pytest`
