"""Persistent FAISS vector store with incremental document updates and metadata filtering."""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import faiss
import numpy as np

logger = logging.getLogger(__name__)


class FaissVectorStore:
    """Stores L2-normalized embeddings in FAISS (cosine similarity via inner product)
    alongside JSON chunk metadata, supporting persistence and incremental CRUD."""

    def __init__(self, index_dir: Path) -> None:
        self.index_dir = Path(index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.index_path = self.index_dir / "faiss.index"
        self.metadata_path = self.index_dir / "metadata.json"

        self.index: Optional[faiss.Index] = None
        self.metadata: List[Dict] = []
        self.dimension: Optional[int] = None
        self.load()

    @property
    def total_chunks(self) -> int:
        return len(self.metadata)

    def unique_documents(self) -> List[Dict]:
        """Return summary records for all indexed documents."""
        docs: Dict[str, Dict] = {}
        for item in self.metadata:
            doc_id = item["doc_id"]
            if doc_id not in docs:
                docs[doc_id] = {
                    "doc_id": doc_id,
                    "file_name": item.get("file_name", ""),
                    "source": item.get("source", ""),
                    "file_type": item.get("file_type", ""),
                    "folder": item.get("folder", ""),
                    "modified_time": item.get("modified_time", ""),
                    "chunk_count": 0,
                }
            docs[doc_id]["chunk_count"] += 1
        return sorted(docs.values(), key=lambda d: (d["folder"], d["file_name"]))

    def load(self) -> None:
        if self.index_path.exists() and self.metadata_path.exists():
            try:
                self.index = faiss.read_index(str(self.index_path))
                self.metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))
                self.dimension = int(self.index.d)
                logger.info(
                    "Loaded FAISS index with %d chunks (dim=%d)",
                    len(self.metadata),
                    self.dimension,
                )
            except Exception as exc:
                logger.warning("Failed to load existing FAISS index, starting fresh: %s", exc)
                self.index = None
                self.metadata = []
                self.dimension = None

    def save(self) -> None:
        self.index_dir.mkdir(parents=True, exist_ok=True)
        if self.index is not None:
            faiss.write_index(self.index, str(self.index_path))
        elif self.index_path.exists():
            self.index_path.unlink()
        self.metadata_path.write_text(json.dumps(self.metadata, indent=2), encoding="utf-8")

    def _ensure_index(self, dim: int) -> None:
        if self.index is None:
            self.dimension = dim
            self.index = faiss.IndexFlatIP(dim)
        elif self.index.d != dim:
            raise ValueError(
                f"Embedding dimension mismatch: store has dim={self.index.d}, got dim={dim}. "
                "Rebuild the index after changing the embedding model."
            )

    def add_chunks(self, chunks: List[Dict], embeddings: np.ndarray) -> int:
        if not chunks:
            return 0
        arr = np.asarray(embeddings, dtype=np.float32)
        if arr.ndim != 2 or arr.shape[0] != len(chunks):
            raise ValueError("Embeddings shape must match (len(chunks), dim)")

        self._ensure_index(int(arr.shape[1]))
        assert self.index is not None
        self.index.add(arr)
        self.metadata.extend(chunks)
        return len(chunks)

    def upsert_document(self, doc_id: str, chunks: List[Dict], embeddings: np.ndarray) -> int:
        """Replace all existing chunks for a document with new ones."""
        self.delete_document(doc_id, persist=False)
        added = self.add_chunks(chunks, embeddings)
        self.save()
        return added

    def delete_document(self, doc_id: str, *, persist: bool = True) -> int:
        """Remove all chunks belonging to `doc_id` and rebuild the flat index."""
        keep_indices = [i for i, item in enumerate(self.metadata) if item.get("doc_id") != doc_id]
        removed = len(self.metadata) - len(keep_indices)
        if removed == 0:
            return 0

        if not keep_indices or self.index is None:
            self.metadata = []
            self.index = None
            if persist:
                self.save()
            return removed

        vectors = np.vstack([self.index.reconstruct(i) for i in keep_indices]).astype(np.float32)
        new_index = faiss.IndexFlatIP(int(vectors.shape[1]))
        new_index.add(vectors)

        self.index = new_index
        self.metadata = [self.metadata[i] for i in keep_indices]
        if persist:
            self.save()
        return removed

    def rename_document(self, doc_id: str, new_file_name: str, new_folder: Optional[str] = None) -> int:
        """Update file_name/folder metadata in-place without re-embedding."""
        updated = 0
        for item in self.metadata:
            if item.get("doc_id") == doc_id:
                item["file_name"] = new_file_name
                if new_folder is not None:
                    item["folder"] = new_folder
                updated += 1
        if updated:
            self.save()
        return updated

    def clear(self) -> None:
        self.index = None
        self.metadata = []
        self.dimension = None
        self.save()

    @staticmethod
    def _matches_filters(meta: Dict, filters: Optional[Dict[str, str]]) -> bool:
        if not filters:
            return True
        for key, expected in filters.items():
            if expected is None or expected == "":
                continue
            actual = str(meta.get(key, "")).lower()
            exp = str(expected).lower()
            if key == "folder":
                if not (actual == exp or actual.startswith(exp + "/")):
                    return False
            elif actual != exp:
                return False
        return True

    def search(
        self,
        query_vector: np.ndarray,
        top_k: int = 5,
        filters: Optional[Dict[str, str]] = None,
        min_score: float = 0.0,
    ) -> List[Tuple[Dict, float]]:
        """Return top-k (chunk_metadata, cosine_similarity_score) pairs matching optional filters."""
        if self.index is None or not self.metadata:
            return []

        q = np.asarray(query_vector, dtype=np.float32)
        if q.ndim == 1:
            q = q.reshape(1, -1)

        if q.shape[1] != self.index.d:
            raise ValueError(
                f"Query embedding dimension ({q.shape[1]}) does not match index ({self.index.d})."
            )

        # Over-fetch when filtering so metadata filters still yield up to top_k hits
        search_k = len(self.metadata) if filters else min(len(self.metadata), max(top_k * 3, top_k))
        scores, indices = self.index.search(q, search_k)

        results: List[Tuple[Dict, float]] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self.metadata):
                continue
            score_val = float(score)
            if score_val < min_score:
                continue
            meta = self.metadata[idx]
            if not self._matches_filters(meta, filters):
                continue
            results.append((meta, score_val))
            if len(results) >= top_k:
                break

        return results
