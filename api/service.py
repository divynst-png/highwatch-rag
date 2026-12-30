"""Service orchestration connecting Drive/local sync, chunking, embedding, FAISS, cache, and LLM."""

import asyncio
import logging
from pathlib import Path
import time
from typing import Dict, List, Optional

from config import Settings
from connectors.google_drive import GoogleDriveConnector, RemoteDriveFile, SyncState
from embedding.embedder import Embedder
from processing.chunker import chunk_document
from processing.document_loader import SUPPORTED_EXTENSIONS, compute_content_hash, load_document
from processing.text_cleaner import clean_text
from search.answer_generator import AnswerGenerator
from search.retriever import QueryCache, Retriever
from search.vector_store import FaissVectorStore

logger = logging.getLogger(__name__)


class RAGService:
    """High-level coordinator for document ingestion and RAG querying."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.settings.ensure_dirs()

        self.embedder = Embedder(
            provider=settings.embedding_provider,
            model_name=settings.embedding_model,
            batch_size=settings.embedding_batch_size,
            openai_api_key=settings.openai_api_key,
            openai_base_url=settings.openai_base_url,
        )
        self.vector_store = FaissVectorStore(index_dir=settings.index_dir)
        self.retriever = Retriever(
            embedder=self.embedder,
            vector_store=self.vector_store,
            default_top_k=settings.default_top_k,
            min_score=settings.min_similarity_score,
        )
        self.answer_generator = AnswerGenerator(
            provider=settings.llm_provider,
            openai_api_key=settings.openai_api_key,
            openai_base_url=settings.openai_base_url,
            openai_model=settings.openai_model,
            gemini_api_key=settings.gemini_api_key,
            gemini_model=settings.gemini_model,
            ollama_base_url=settings.ollama_base_url,
            ollama_model=settings.ollama_model,
            timeout_seconds=settings.llm_timeout_seconds,
            gemini_backup_model=settings.gemini_backup_model,
        )
        self.cache = QueryCache(
            max_size=settings.cache_max_size,
            ttl_seconds=settings.cache_ttl_seconds,
        )
        self.drive_connector = GoogleDriveConnector(
            auth_mode=settings.google_auth_mode,
            service_account_file=settings.google_service_account_file,
            oauth_client_secrets_file=settings.google_oauth_client_secrets_file,
            oauth_token_file=settings.google_oauth_token_file,
            download_dir=settings.drive_download_dir,
        )
        self._lock: Optional[asyncio.Lock] = None

    @property
    def _sync_lock(self) -> asyncio.Lock:
        # Created on first use: Python 3.9 ties a lock to the event loop it is made in
        if self._lock is None:
            self._lock = asyncio.Lock()
        return self._lock

    def _is_excluded(self, folder: str) -> bool:
        blocked = {n.strip().lower() for n in self.settings.exclude_folders.split(",") if n.strip()}
        return any(part.lower() in blocked for part in folder.split("/"))

    def _index_loaded_document(self, document: Dict) -> int:
        document["text"] = clean_text(document["text"])
        chunks = chunk_document(
            document,
            chunk_size=self.settings.chunk_size_words,
            overlap=self.settings.chunk_overlap_words,
        )
        if not chunks:
            raise ValueError("Document produced zero chunks after cleaning")

        embeddings = self.embedder.embed_texts([c["text"] for c in chunks])
        self.vector_store.upsert_document(document["doc_id"], chunks, embeddings)
        return len(chunks)

    def _sync_drive_blocking(self, folder_id: str, force_full_sync: bool) -> Dict:
        start = time.monotonic()
        state = SyncState() if force_full_sync else SyncState.load(self.settings.sync_state_path)
        listed = self.drive_connector.list_files_recursive(folder_id)
        remote_files = [rf for rf in listed if not self._is_excluded(rf.folder)]
        excluded_count = len(listed) - len(remote_files)

        unsupported_count = sum(1 for rf in remote_files if rf.target_extension is None)
        added, modified, renamed, unchanged_ids, deleted_ids = self.drive_connector.compute_diff(
            remote_files, state
        )

        failed: List[Dict] = []
        added_count = 0
        modified_count = 0
        renamed_count = 0
        deleted_count = 0

        # Handle deletions
        for doc_id in deleted_ids:
            self.vector_store.delete_document(doc_id)
            prev = state.files.pop(doc_id, None)
            if prev and prev.get("local_path"):
                Path(prev["local_path"]).unlink(missing_ok=True)
            deleted_count += 1

        # Handle renames without re-embedding
        for rf in renamed:
            self.vector_store.rename_document(rf.file_id, rf.name, rf.folder)
            if rf.file_id in state.files:
                state.files[rf.file_id]["file_name"] = rf.name
                state.files[rf.file_id]["folder"] = rf.folder
                state.files[rf.file_id]["modified_time"] = rf.modified_time
            renamed_count += 1

        # Handle additions and modifications
        def process_remote(rf: RemoteDriveFile, is_update: bool) -> bool:
            try:
                local_path = self.drive_connector.download_file(rf)
                doc = load_document(
                    local_path,
                    self.settings.drive_download_dir,
                    source="gdrive",
                    doc_id=rf.file_id,
                    file_name=rf.name,
                    folder=rf.folder,
                    modified_time=rf.modified_time,
                )
                if doc is None:
                    return False
                self._index_loaded_document(doc)
                state.files[rf.file_id] = {
                    "source": "gdrive",
                    "file_name": rf.name,
                    "folder": rf.folder,
                    "modified_time": rf.modified_time,
                    "md5_checksum": rf.md5_checksum,
                    "content_hash": doc["content_hash"],
                    "local_path": str(local_path),
                }
                return True
            except Exception as exc:
                logger.warning("Failed processing Drive file %s (%s): %s", rf.name, rf.file_id, exc)
                failed.append({"file_name": rf.name, "doc_id": rf.file_id, "reason": str(exc)})
                return False

        for rf in added:
            if process_remote(rf, is_update=False):
                added_count += 1

        for rf in modified:
            if process_remote(rf, is_update=True):
                modified_count += 1

        state.save(self.settings.sync_state_path)
        if added_count or modified_count or renamed_count or deleted_count:
            self.cache.clear()

        return {
            "status": "completed",
            "source": "gdrive",
            "added": added_count,
            "modified": modified_count,
            "renamed": renamed_count,
            "deleted": deleted_count,
            "skipped_unchanged": len(unchanged_ids),
            "unsupported": unsupported_count,
            "excluded": excluded_count,
            "failed": failed,
            "total_documents": len(self.vector_store.unique_documents()),
            "total_chunks": self.vector_store.total_chunks,
            "duration_seconds": round(time.monotonic() - start, 3),
        }

    def _sync_local_blocking(self, folder_path: str, source: str, force_full_sync: bool) -> Dict:
        start = time.monotonic()
        root = Path(folder_path)
        if not root.exists() or not root.is_dir():
            raise FileNotFoundError(f"Local folder not found: '{folder_path}'")

        state = SyncState() if force_full_sync else SyncState.load(self.settings.sync_state_path)
        active_doc_ids = set()

        added_count = 0
        excluded_count = 0
        modified_count = 0
        skipped_unchanged = 0
        unsupported_count = 0
        deleted_count = 0
        failed: List[Dict] = []

        for file_path in sorted(root.rglob("*")):
            if not file_path.is_file() or file_path.name.startswith("."):
                continue

            if self._is_excluded(file_path.relative_to(root).parent.as_posix()):
                excluded_count += 1
                continue

            ext = file_path.suffix.lower()
            if ext not in SUPPORTED_EXTENSIONS:
                unsupported_count += 1
                continue

            doc_id = file_path.relative_to(root).as_posix()
            active_doc_ids.add(doc_id)

            try:
                content_hash = compute_content_hash(file_path)
                prev = state.files.get(doc_id)
                if prev and prev.get("content_hash") == content_hash and not force_full_sync:
                    skipped_unchanged += 1
                    continue

                doc = load_document(file_path, root, source=source, doc_id=doc_id)
                if doc is None:
                    unsupported_count += 1
                    continue

                self._index_loaded_document(doc)
                state.files[doc_id] = {
                    "source": source,
                    "file_name": doc["file_name"],
                    "folder": doc["folder"],
                    "content_hash": doc["content_hash"],
                }
                if prev:
                    modified_count += 1
                else:
                    added_count += 1
            except Exception as exc:
                logger.warning("Failed processing local file %s: %s", file_path.name, exc)
                failed.append({"file_name": file_path.name, "doc_id": doc_id, "reason": str(exc)})

        # Detect deletions for this source
        stale_ids = [
            fid for fid, meta in state.files.items()
            if meta.get("source") == source and fid not in active_doc_ids
        ]
        for doc_id in stale_ids:
            self.vector_store.delete_document(doc_id)
            state.files.pop(doc_id, None)
            deleted_count += 1

        state.save(self.settings.sync_state_path)
        if added_count or modified_count or deleted_count:
            self.cache.clear()

        return {
            "status": "completed",
            "source": source,
            "added": added_count,
            "modified": modified_count,
            "renamed": 0,
            "deleted": deleted_count,
            "skipped_unchanged": skipped_unchanged,
            "unsupported": unsupported_count,
            "excluded": excluded_count,
            "failed": failed,
            "total_documents": len(self.vector_store.unique_documents()),
            "total_chunks": self.vector_store.total_chunks,
            "duration_seconds": round(time.monotonic() - start, 3),
        }

    async def sync_drive(self, folder_id: Optional[str] = None, force_full_sync: bool = False) -> Dict:
        target_folder = (folder_id or self.settings.google_drive_folder_id).strip()
        if not target_folder:
            raise ValueError(
                "No Google Drive folder ID provided. Pass folder_id in the request body "
                "or set GOOGLE_DRIVE_FOLDER_ID in your .env file."
            )
        async with self._sync_lock:
            return await asyncio.to_thread(self._sync_drive_blocking, target_folder, force_full_sync)

    async def sync_local(
        self, folder_path: str, source: str = "local", force_full_sync: bool = False
    ) -> Dict:
        async with self._sync_lock:
            return await asyncio.to_thread(self._sync_local_blocking, folder_path, source, force_full_sync)

    def _ingest_uploaded_files_blocking(self, items: List[Dict], folder: str) -> Dict:
        start = time.monotonic()
        clean_folder = (folder or "Uploads").strip().strip("/\\") or "Uploads"
        # Prevent path traversal in folder name
        safe_folder = Path(clean_folder).name or "Uploads"
        if self._is_excluded(safe_folder):
            raise ValueError(f"Folder '{safe_folder}' is excluded from indexing")
        upload_root = self.settings.storage_dir / "uploads"
        dest_dir = upload_root / safe_folder
        dest_dir.mkdir(parents=True, exist_ok=True)

        state = SyncState.load(self.settings.sync_state_path)
        uploaded: List[Dict] = []
        failed: List[Dict] = []

        for item in items:
            raw_name = item["filename"] or "untitled"
            safe_name = Path(raw_name).name
            ext = Path(safe_name).suffix.lower()
            if ext not in SUPPORTED_EXTENSIONS:
                failed.append(
                    {
                        "file_name": safe_name,
                        "doc_id": f"{safe_folder}/{safe_name}",
                        "reason": f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(SUPPORTED_EXTENSIONS))}",
                    }
                )
                continue

            dest_path = dest_dir / safe_name
            doc_id = f"uploads/{safe_folder}/{safe_name}"

            try:
                dest_path.write_bytes(item["content"])
                doc = load_document(
                    dest_path,
                    upload_root,
                    source="upload",
                    doc_id=doc_id,
                    file_name=safe_name,
                    folder=safe_folder,
                )
                if doc is None:
                    raise ValueError(f"Unsupported file type '{ext}'")

                chunk_count = self._index_loaded_document(doc)
                state.files[doc_id] = {
                    "source": "upload",
                    "file_name": safe_name,
                    "folder": safe_folder,
                    "content_hash": doc["content_hash"],
                    "local_path": str(dest_path),
                }
                uploaded.append(
                    {
                        "file_name": safe_name,
                        "doc_id": doc_id,
                        "folder": safe_folder,
                        "chunks_indexed": chunk_count,
                    }
                )
            except Exception as exc:
                logger.warning("Failed processing uploaded file %s: %s", safe_name, exc)
                failed.append(
                    {
                        "file_name": safe_name,
                        "doc_id": doc_id,
                        "reason": str(exc),
                    }
                )

        state.save(self.settings.sync_state_path)
        if uploaded:
            self.cache.clear()

        return {
            "status": "completed",
            "uploaded": uploaded,
            "failed": failed,
            "total_documents": len(self.vector_store.unique_documents()),
            "total_chunks": self.vector_store.total_chunks,
            "duration_seconds": round(time.monotonic() - start, 3),
        }

    async def ingest_uploads(self, items: List[Dict], folder: str = "Uploads") -> Dict:
        async with self._sync_lock:
            return await asyncio.to_thread(self._ingest_uploaded_files_blocking, items, folder)

    def ask(
        self,
        query: str,
        *,
        top_k: Optional[int] = None,
        filters: Optional[Dict[str, str]] = None,
        include_chunks: bool = False,
    ) -> Dict:
        start = time.monotonic()
        k = top_k or self.settings.default_top_k
        cache_key = QueryCache.make_key(query, k, filters)

        if self.settings.cache_enabled:
            cached = self.cache.get(cache_key)
            if cached is not None:
                result = dict(cached)
                result["cached"] = True
                result["latency_ms"] = round((time.monotonic() - start) * 1000, 2)
                if not include_chunks:
                    result["chunks"] = None
                return result

        hits = self.retriever.retrieve(query=query, top_k=k, filters=filters)
        generated = self.answer_generator.generate(query=query, chunks=hits)

        response = {
            "answer": generated["answer"],
            "sources": generated["sources"],
            "provider_used": generated["provider_used"],
            "cached": False,
            "latency_ms": round((time.monotonic() - start) * 1000, 2),
            "chunks": hits if include_chunks else None,
        }

        if self.settings.cache_enabled:
            cacheable = dict(response)
            cacheable["chunks"] = hits
            self.cache.set(cache_key, cacheable)

        return response

    def status(self) -> Dict:
        return {
            "app_name": self.settings.app_name,
            "embedding_provider": self.settings.embedding_provider,
            "embedding_model": self.settings.embedding_model,
            "llm_provider": self.answer_generator.resolve_provider(),
            "total_documents": len(self.vector_store.unique_documents()),
            "total_chunks": self.vector_store.total_chunks,
            "cache_enabled": self.settings.cache_enabled,
            "cache_stats": self.cache.stats(),
        }
