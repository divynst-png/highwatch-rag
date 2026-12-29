"""Semantic retriever with metadata filtering and TTL LRU query cache."""

from collections import OrderedDict
import json
import time
from typing import Dict, List, Optional, Tuple

from embedding.embedder import Embedder
from search.vector_store import FaissVectorStore


class QueryCache:
    """Thread-simple in-memory LRU cache with TTL expiration."""

    def __init__(self, max_size: int = 128, ttl_seconds: int = 300) -> None:
        self.max_size = max(1, max_size)
        self.ttl_seconds = max(1, ttl_seconds)
        self._store: "OrderedDict[str, Tuple[float, Dict]]" = OrderedDict()
        self.hits = 0
        self.misses = 0

    @staticmethod
    def make_key(query: str, top_k: int, filters: Optional[Dict[str, str]]) -> str:
        payload = {
            "q": " ".join(query.lower().split()),
            "k": top_k,
            "f": {k: str(v).lower() for k, v in sorted((filters or {}).items()) if v},
        }
        return json.dumps(payload, sort_keys=True)

    def get(self, key: str) -> Optional[Dict]:
        entry = self._store.get(key)
        if entry is None:
            self.misses += 1
            return None
        ts, value = entry
        if (time.monotonic() - ts) > self.ttl_seconds:
            del self._store[key]
            self.misses += 1
            return None
        self._store.move_to_end(key)
        self.hits += 1
        return value

    def set(self, key: str, value: Dict) -> None:
        if key in self._store:
            self._store.move_to_end(key)
        self._store[key] = (time.monotonic(), value)
        while len(self._store) > self.max_size:
            self._store.popitem(last=False)

    def clear(self) -> None:
        self._store.clear()
        self.hits = 0
        self.misses = 0

    def stats(self) -> Dict[str, int]:
        return {
            "size": len(self._store),
            "max_size": self.max_size,
            "ttl_seconds": self.ttl_seconds,
            "hits": self.hits,
            "misses": self.misses,
        }


class Retriever:
    """Embeds queries and retrieves top relevant document chunks."""

    def __init__(
        self,
        embedder: Embedder,
        vector_store: FaissVectorStore,
        *,
        default_top_k: int = 5,
        min_score: float = 0.15,
    ) -> None:
        self.embedder = embedder
        self.vector_store = vector_store
        self.default_top_k = default_top_k
        self.min_score = min_score

    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        filters: Optional[Dict[str, str]] = None,
        min_score: Optional[float] = None,
    ) -> List[Dict]:
        k = top_k or self.default_top_k
        threshold = self.min_score if min_score is None else min_score
        query_vector = self.embedder.embed_query(query)
        raw_hits = self.vector_store.search(
            query_vector=query_vector,
            top_k=k,
            filters=filters,
            min_score=threshold,
        )

        hits: List[Dict] = []
        for meta, score in raw_hits:
            hits.append(
                {
                    "chunk_id": meta.get("chunk_id", ""),
                    "doc_id": meta.get("doc_id", ""),
                    "file_name": meta.get("file_name", ""),
                    "source": meta.get("source", ""),
                    "folder": meta.get("folder", ""),
                    "file_type": meta.get("file_type", ""),
                    "chunk_index": meta.get("chunk_index", 0),
                    "score": round(score, 4),
                    "text": meta.get("text", ""),
                }
            )
        return hits
