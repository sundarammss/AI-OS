# ChromaDB Client Integration

## Overview
The `backend/app/chroma` package provides client connectivity and collection management for ChromaDB persistent vector storage. It establishes a singleton client instance, selects appropriate embedding functions with fallback mechanisms, and exposes the cosine-similarity collection used for semantic study resource retrieval.

## Interface
- `CHROMA_DIR: Path` [chroma_client.py:CHROMA_DIR]
- `get_study_resources_collection() -> Collection` [chroma_client.py:get_study_resources_collection]

## Invariants
- Singleton client lifecycle: `_client` and `_embedding_function` are instantiated only once when `_client` is None [chroma_client.py:_get_client_and_ef]
- Embedding fallback: defaults to `DefaultEmbeddingFunction()` if `SentenceTransformerEmbeddingFunction(model_name='all-MiniLM-L6-v2')` raises an Exception [chroma_client.py:_get_client_and_ef]
- Collection name is strictly `'study_resources'` with cosine distance space configuration `{'hnsw:space': 'cosine'}` [chroma_client.py:get_study_resources_collection]

## Side Effects
- Creates persistent storage directory via `CHROMA_DIR.mkdir(parents=True, exist_ok=True)` on the local filesystem [chroma_client.py:CHROMA_DIR.mkdir]
- Instantiates `chromadb.PersistentClient` targeting disk storage and mutates module singletons [chroma_client.py:_get_client_and_ef]
- Modifies or creates collection state in persistent ChromaDB storage via `get_or_create_collection` [chroma_client.py:get_study_resources_collection]

## Verification
- Run: `pytest`
