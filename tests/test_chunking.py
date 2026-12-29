"""Tests for paragraph/sentence-aware chunking with overlap and metadata."""

import unittest

from processing.chunker import chunk_document


class TestChunking(unittest.TestCase):
    def test_invalid_parameters_raise(self):
        doc = {"doc_id": "a", "file_name": "a.txt", "source": "local", "text": "hello world"}
        with self.assertRaises(ValueError):
            chunk_document(doc, chunk_size=0, overlap=0)
        with self.assertRaises(ValueError):
            chunk_document(doc, chunk_size=10, overlap=10)
        with self.assertRaises(ValueError):
            chunk_document(doc, chunk_size=10, overlap=-1)

    def test_empty_text_returns_empty_list(self):
        doc = {"doc_id": "a", "file_name": "a.txt", "source": "local", "text": "   "}
        self.assertEqual(chunk_document(doc), [])

    def test_multi_chunk_with_overlap_and_metadata(self):
        paragraphs = [f"Paragraph {i}. " + " ".join(["policy"] * 30) for i in range(6)]
        doc = {
            "doc_id": "Policies/sample.pdf",
            "file_name": "sample.pdf",
            "source": "gdrive",
            "file_type": ".pdf",
            "folder": "Policies",
            "modified_time": "2026-12-01T00:00:00Z",
            "content_hash": "abc123",
            "text": "\n\n".join(paragraphs),
        }
        chunks = chunk_document(doc, chunk_size=80, overlap=15)
        self.assertGreater(len(chunks), 2)
        for idx, chunk in enumerate(chunks):
            self.assertEqual(chunk["doc_id"], "Policies/sample.pdf")
            self.assertEqual(chunk["file_name"], "sample.pdf")
            self.assertEqual(chunk["source"], "gdrive")
            self.assertEqual(chunk["folder"], "Policies")
            self.assertEqual(chunk["chunk_index"], idx)
            self.assertEqual(chunk["total_chunks"], len(chunks))
            self.assertEqual(len(chunk["chunk_id"]), 20)

    def test_chunk_ids_are_deterministic(self):
        doc = {
            "doc_id": "doc1",
            "file_name": "doc1.txt",
            "source": "gdrive",
            "text": "Refunds are processed within 7 business days after verification.",
        }
        c1 = chunk_document(doc, chunk_size=50, overlap=10)
        c2 = chunk_document(doc, chunk_size=50, overlap=10)
        self.assertEqual(c1, c2)


if __name__ == "__main__":
    unittest.main()
