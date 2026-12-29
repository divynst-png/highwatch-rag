"""Paragraph- and sentence-aware document chunker with overlap and metadata."""

import hashlib
import re
from typing import Dict, List


_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9])")


def _split_into_units(text: str, max_words: int) -> List[str]:
    """Split text into paragraph units, further splitting oversized paragraphs into sentences/words."""
    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    units: List[str] = []

    for para in paragraphs:
        para_words = para.split()
        if len(para_words) <= max_words:
            units.append(para)
            continue

        sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(para) if s.strip()]
        for sentence in sentences:
            s_words = sentence.split()
            if len(s_words) <= max_words:
                units.append(sentence)
            else:
                # Hard-split an exceptionally long sentence/table row
                for idx in range(0, len(s_words), max_words):
                    units.append(" ".join(s_words[idx : idx + max_words]))

    return units


def _take_overlap_words(text_blocks: List[str], overlap: int) -> List[str]:
    """Return trailing words from accumulated blocks up to `overlap` words."""
    if overlap <= 0 or not text_blocks:
        return []
    words = " ".join(text_blocks).split()
    return words[-overlap:]


def chunk_document(
    document: Dict,
    chunk_size: int = 220,
    overlap: int = 40,
) -> List[Dict]:
    """Split a cleaned document into overlapping, semantically coherent chunks.

    Args:
        document: dict containing at least `doc_id`, `file_name`, `text`, `source`.
        chunk_size: target maximum words per chunk.
        overlap: number of trailing words carried into the next chunk for continuity.

    Returns:
        List of chunk dicts ready for embedding and vector storage.
    """
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk_size or overlap (require chunk_size > 0 and 0 <= overlap < chunk_size)")

    text = (document.get("text") or "").strip()
    if not text:
        return []

    units = _split_into_units(text, max_words=chunk_size)
    raw_chunks: List[str] = []

    current_units: List[str] = []
    current_word_count = 0

    for unit in units:
        unit_words = len(unit.split())

        if current_units and current_word_count + unit_words > chunk_size:
            raw_chunks.append("\n\n".join(current_units).strip())
            overlap_words = _take_overlap_words(current_units, overlap)
            if overlap_words:
                overlap_text = " ".join(overlap_words)
                current_units = [overlap_text]
                current_word_count = len(overlap_words)
            else:
                current_units = []
                current_word_count = 0

        current_units.append(unit)
        current_word_count += unit_words

    if current_units:
        final_text = "\n\n".join(current_units).strip()
        if final_text and (not raw_chunks or final_text != raw_chunks[-1]):
            raw_chunks.append(final_text)

    total_chunks = len(raw_chunks)
    doc_id = document["doc_id"]
    chunks: List[Dict] = []

    for idx, chunk_text in enumerate(raw_chunks):
        chunk_id = hashlib.sha256(
            f"{doc_id}:{idx}:{chunk_text}".encode("utf-8")
        ).hexdigest()[:20]

        chunks.append(
            {
                "chunk_id": chunk_id,
                "doc_id": doc_id,
                "file_name": document["file_name"],
                "source": document.get("source", "local"),
                "file_type": document.get("file_type", ""),
                "folder": document.get("folder", ""),
                "modified_time": document.get("modified_time", ""),
                "content_hash": document.get("content_hash", ""),
                "chunk_index": idx,
                "total_chunks": total_chunks,
                "text": chunk_text,
            }
        )

    return chunks
