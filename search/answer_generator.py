"""Grounded LLM answer generation with OpenAI, Gemini, Ollama, and extractive fallback."""

import logging
import re
from typing import Dict, List, Tuple

import requests

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a careful company knowledge assistant. "
    "Answer the user's question using ONLY the provided context snippets. "
    "If the context does not contain enough information to answer, state clearly "
    "that the information was not found in the indexed documents. "
    "Cite source filenames inline when stating facts."
)


def _format_context(chunks: List[Dict]) -> str:
    blocks = []
    for idx, chunk in enumerate(chunks, start=1):
        source = chunk.get("file_name", "unknown")
        folder = chunk.get("folder", "")
        label = f"{folder}/{source}" if folder else source
        blocks.append(f"[Source {idx}: {label}]\n{chunk.get('text', '')}")
    return "\n\n".join(blocks)


def _unique_sources(chunks: List[Dict]) -> List[str]:
    seen = set()
    sources: List[str] = []
    for chunk in chunks:
        name = chunk.get("file_name", "")
        if name and name not in seen:
            seen.add(name)
            sources.append(name)
    return sources


def _extractive_answer(query: str, chunks: List[Dict]) -> str:
    """Fallback grounded answer when no external LLM API key is configured.

    Ranks sentences from the top retrieved chunks by keyword overlap with the query
    and returns the most relevant excerpts verbatim with citations.
    """
    if not chunks:
        return "I could not find relevant information in the indexed documents to answer that question."

    stopwords = {
        "the", "a", "an", "is", "are", "was", "were", "what", "how", "when", "where",
        "who", "our", "my", "your", "do", "does", "did", "can", "should", "in", "on",
        "of", "for", "to", "with", "about", "and", "or", "by", "at", "it", "this", "that",
    }
    query_terms = {
        t for t in re.findall(r"[a-z0-9]+", query.lower()) if len(t) > 1 and t not in stopwords
    }

    scored_sentences: List[Tuple[float, str, str]] = []
    for rank, chunk in enumerate(chunks[:3]):
        text = chunk.get("text", "")
        source = chunk.get("file_name", "document")
        sentences = re.split(r"(?<=[.!?])\s+|\n+", text)
        for sent in sentences:
            cleaned = sent.strip()
            if len(cleaned) < 12:
                continue
            sent_terms = set(re.findall(r"[a-z0-9]+", cleaned.lower()))
            overlap = len(query_terms & sent_terms)
            # Small tie-breaker favoring higher-ranked retrieval chunks
            score = overlap + max(0.0, 0.5 - rank * 0.15)
            scored_sentences.append((score, cleaned, source))

    scored_sentences.sort(key=lambda item: item[0], reverse=True)
    selected: List[str] = []
    seen = set()
    for _, sent, source in scored_sentences:
        if sent in seen:
            continue
        seen.add(sent)
        selected.append(f"{sent} ({source})")
        if len(selected) >= 3:
            break

    if not selected:
        top = chunks[0]
        return f"{top.get('text', '')[:500]} ({top.get('file_name', 'document')})"

    return "Based on the indexed documents: " + " ".join(selected)


class AnswerGenerator:
    """Generates answers strictly grounded in retrieved document chunks."""

    def __init__(
        self,
        *,
        provider: str = "auto",
        openai_api_key: str = "",
        openai_base_url: str = "https://api.openai.com/v1",
        openai_model: str = "gpt-4o-mini",
        gemini_api_key: str = "",
        gemini_model: str = "gemini-2.0-flash",
        ollama_base_url: str = "http://localhost:11434",
        ollama_model: str = "llama3.2",
        timeout_seconds: int = 30,
    ) -> None:
        self.requested_provider = provider.lower().strip()
        self.openai_api_key = openai_api_key
        self.openai_base_url = openai_base_url.rstrip("/")
        self.openai_model = openai_model
        self.gemini_api_key = gemini_api_key
        self.gemini_model = gemini_model
        self.ollama_base_url = ollama_base_url.rstrip("/")
        self.ollama_model = ollama_model
        self.timeout_seconds = timeout_seconds

    def resolve_provider(self) -> str:
        if self.requested_provider != "auto":
            return self.requested_provider
        if self.openai_api_key:
            return "openai"
        if self.gemini_api_key:
            return "gemini"
        return "extractive"

    def _call_openai(self, query: str, context: str) -> str:
        url = f"{self.openai_base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.openai_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.openai_model,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {query}"},
            ],
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=self.timeout_seconds)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()

    def _call_gemini(self, query: str, context: str) -> str:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.gemini_model}:generateContent?key={self.gemini_api_key}"
        )
        payload = {
            "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": [
                {"parts": [{"text": f"Context:\n{context}\n\nQuestion: {query}"}]}
            ],
            "generationConfig": {"temperature": 0.1},
        }
        resp = requests.post(url, json=payload, timeout=self.timeout_seconds)
        resp.raise_for_status()
        candidates = resp.json().get("candidates", [])
        if not candidates:
            return ""
        return candidates[0]["content"]["parts"][0]["text"].strip()

    def _call_ollama(self, query: str, context: str) -> str:
        url = f"{self.ollama_base_url}/api/chat"
        payload = {
            "model": self.ollama_model,
            "stream": False,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {query}"},
            ],
        }
        resp = requests.post(url, json=payload, timeout=self.timeout_seconds)
        resp.raise_for_status()
        return resp.json()["message"]["content"].strip()

    def generate(self, query: str, chunks: List[Dict]) -> Dict:
        if not chunks:
            return {
                "answer": "I could not find relevant information in the indexed documents to answer that question.",
                "sources": [],
                "provider_used": self.resolve_provider(),
            }

        provider = self.resolve_provider()
        context = _format_context(chunks)
        sources = _unique_sources(chunks)

        try:
            if provider == "openai":
                answer = self._call_openai(query, context)
            elif provider == "gemini":
                answer = self._call_gemini(query, context)
            elif provider == "ollama":
                answer = self._call_ollama(query, context)
            else:
                answer = _extractive_answer(query, chunks)
                provider = "extractive"
        except Exception as exc:
            logger.warning("LLM provider '%s' failed (%s); falling back to extractive answer.", provider, exc)
            answer = _extractive_answer(query, chunks)
            provider = "extractive_fallback"

        return {
            "answer": answer,
            "sources": sources,
            "provider_used": provider,
        }
