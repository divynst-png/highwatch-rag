"""Embedding layer supporting SentenceTransformers, OpenAI API, and deterministic local hashing."""

import hashlib
import logging
import re
from typing import List, Optional

import numpy as np
import requests

logger = logging.getLogger(__name__)


def _l2_normalize(vectors: np.ndarray) -> np.ndarray:
    if vectors.size == 0:
        return vectors.astype(np.float32)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return (vectors / norms).astype(np.float32)


class Embedder:
    """Batch text embedder producing L2-normalized float32 vectors."""

    def __init__(
        self,
        provider: str = "sentence_transformers",
        model_name: str = "all-MiniLM-L6-v2",
        batch_size: int = 32,
        openai_api_key: str = "",
        openai_base_url: str = "https://api.openai.com/v1",
        hash_dim: int = 384,
    ) -> None:
        self.provider = provider.lower().strip()
        self.model_name = model_name
        self.batch_size = max(1, batch_size)
        self.openai_api_key = openai_api_key
        self.openai_base_url = openai_base_url.rstrip("/")
        self.hash_dim = hash_dim
        self._st_model = None
        self._dimension: Optional[int] = None

    def _get_st_model(self):
        if self._st_model is None:
            from sentence_transformers import SentenceTransformer

            logger.info("Loading SentenceTransformer model '%s'...", self.model_name)
            self._st_model = SentenceTransformer(self.model_name)
            self._dimension = int(self._st_model.get_sentence_embedding_dimension())
        return self._st_model

    @property
    def dimension(self) -> int:
        if self._dimension is not None:
            return self._dimension
        if self.provider == "local_hash":
            self._dimension = self.hash_dim
            return self._dimension
        if self.provider == "sentence_transformers":
            self._get_st_model()
            return self._dimension or 384
        # OpenAI embedding dimension is discovered dynamically on first call
        return 1536

    def _embed_local_hash(self, texts: List[str]) -> np.ndarray:
        """Fast deterministic hashing-based embedder (offline / unit-test friendly)."""
        vectors = np.zeros((len(texts), self.hash_dim), dtype=np.float32)
        for row_idx, text in enumerate(texts):
            tokens = re.findall(r"[a-z0-9]+", text.lower())
            # Unigrams + bigrams for better lexical matching
            features = tokens + [f"{tokens[i]}_{tokens[i + 1]}" for i in range(len(tokens) - 1)]
            for feat in features:
                digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
                val = int.from_bytes(digest, "little")
                bucket = val % self.hash_dim
                sign = 1.0 if ((val >> 63) & 1) == 0 else -1.0
                vectors[row_idx, bucket] += sign
        return _l2_normalize(vectors)

    def _embed_openai(self, texts: List[str]) -> np.ndarray:
        if not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when EMBEDDING_PROVIDER=openai.")
        all_vecs: List[List[float]] = []
        url = f"{self.openai_base_url}/embeddings"
        headers = {
            "Authorization": f"Bearer {self.openai_api_key}",
            "Content-Type": "application/json",
        }
        for start in range(0, len(texts), self.batch_size):
            batch = texts[start : start + self.batch_size]
            resp = requests.post(
                url,
                headers=headers,
                json={"model": self.model_name, "input": batch},
                timeout=60,
            )
            resp.raise_for_status()
            data = sorted(resp.json()["data"], key=lambda item: item["index"])
            all_vecs.extend(item["embedding"] for item in data)

        arr = np.asarray(all_vecs, dtype=np.float32)
        self._dimension = int(arr.shape[1]) if arr.ndim == 2 else self._dimension
        return _l2_normalize(arr)

    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """Embed a batch of texts into an (N, D) float32 L2-normalized numpy array."""
        if not texts:
            return np.empty((0, self.dimension), dtype=np.float32)

        if self.provider == "local_hash":
            return self._embed_local_hash(texts)

        if self.provider == "openai":
            return self._embed_openai(texts)

        if self.provider == "sentence_transformers":
            model = self._get_st_model()
            embeddings = model.encode(
                texts,
                batch_size=self.batch_size,
                show_progress_bar=False,
                normalize_embeddings=True,
                convert_to_numpy=True,
            )
            return np.asarray(embeddings, dtype=np.float32)

        raise ValueError(
            f"Unsupported embedding provider '{self.provider}'. "
            "Use 'sentence_transformers', 'openai', or 'local_hash'."
        )

    def embed_query(self, query: str) -> np.ndarray:
        """Embed a single query string into a (1, D) float32 array."""
        return self.embed_texts([query])
