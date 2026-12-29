"""Tests for Embedder, FaissVectorStore CRUD/filtering, QueryCache, and Google Drive diffing."""

from pathlib import Path
import tempfile
import unittest

from connectors.google_drive import GoogleDriveConnector, RemoteDriveFile, SyncState
from embedding.embedder import Embedder
from search.retriever import QueryCache, Retriever
from search.vector_store import FaissVectorStore


class TestRetrieval(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.index_dir = Path(self.tmp.name) / "index"
        self.embedder = Embedder(provider="local_hash", hash_dim=256)
        self.store = FaissVectorStore(index_dir=self.index_dir)
        self.retriever = Retriever(self.embedder, self.store, default_top_k=3, min_score=0.0)

    def tearDown(self):
        self.tmp.cleanup()

    def test_upsert_filter_rename_delete_and_persistence(self):
        chunks_a = [
            {
                "chunk_id": "c1",
                "doc_id": "doc_refund",
                "file_name": "Refund_Policy.pdf",
                "source": "gdrive",
                "folder": "Policies",
                "file_type": ".pdf",
                "chunk_index": 0,
                "text": "Customers can request a full refund within 30 days of purchase.",
            }
        ]
        chunks_b = [
            {
                "chunk_id": "c2",
                "doc_id": "doc_leave",
                "file_name": "Leave_Policy.docx",
                "source": "gdrive",
                "folder": "HR",
                "file_type": ".docx",
                "chunk_index": 0,
                "text": "Interns receive 12 earned leaves per year with manager approval.",
            }
        ]
        self.store.upsert_document("doc_refund", chunks_a, self.embedder.embed_texts([chunks_a[0]["text"]]))
        self.store.upsert_document("doc_leave", chunks_b, self.embedder.embed_texts([chunks_b[0]["text"]]))

        # Retrieval matches refund document
        hits = self.retriever.retrieve("refund policy days")
        self.assertEqual(hits[0]["doc_id"], "doc_refund")

        # Metadata filter restricts to HR folder
        hr_hits = self.retriever.retrieve("policy", filters={"folder": "HR"})
        self.assertEqual(len(hr_hits), 1)
        self.assertEqual(hr_hits[0]["doc_id"], "doc_leave")

        # Rename updates metadata in place
        updated = self.store.rename_document("doc_refund", "Refund_Policy_v2.pdf", "Policies")
        self.assertEqual(updated, 1)

        # Persistence check
        reloaded = FaissVectorStore(index_dir=self.index_dir)
        self.assertEqual(reloaded.total_chunks, 2)
        names = {d["file_name"] for d in reloaded.unique_documents()}
        self.assertIn("Refund_Policy_v2.pdf", names)

        # Delete removes chunks cleanly
        removed = reloaded.delete_document("doc_leave")
        self.assertEqual(removed, 1)
        self.assertEqual(reloaded.total_chunks, 1)

    def test_query_cache_hit_and_clear(self):
        cache = QueryCache(max_size=2, ttl_seconds=60)
        key = QueryCache.make_key("What is our refund policy?", 5, {"folder": "Policies"})
        self.assertIsNone(cache.get(key))
        cache.set(key, {"answer": "30 days", "sources": ["Refund_Policy.pdf"]})
        self.assertEqual(cache.get(key)["answer"], "30 days")
        stats = cache.stats()
        self.assertEqual(stats["hits"], 1)
        self.assertEqual(stats["misses"], 1)
        cache.clear()
        self.assertEqual(cache.stats()["size"], 0)

    def test_drive_incremental_diff(self):
        connector = GoogleDriveConnector(download_dir=Path(self.tmp.name) / "dl")
        state = SyncState(
            files={
                "id_same": {
                    "source": "gdrive",
                    "file_name": "a.pdf",
                    "folder": "Policies",
                    "modified_time": "t1",
                    "md5_checksum": "m1",
                },
                "id_edit": {
                    "source": "gdrive",
                    "file_name": "b.pdf",
                    "folder": "Policies",
                    "modified_time": "t1",
                    "md5_checksum": "m1",
                },
                "id_rename": {
                    "source": "gdrive",
                    "file_name": "old.txt",
                    "folder": "SOPs",
                    "modified_time": "t1",
                    "md5_checksum": "m2",
                },
                "id_deleted": {
                    "source": "gdrive",
                    "file_name": "gone.pdf",
                    "folder": "HR",
                    "modified_time": "t1",
                    "md5_checksum": "m3",
                },
            }
        )
        remote = [
            RemoteDriveFile("id_same", "a.pdf", "application/pdf", "Policies", "t1", "m1"),
            RemoteDriveFile("id_edit", "b.pdf", "application/pdf", "Policies", "t2", "m9"),
            RemoteDriveFile("id_rename", "new.txt", "text/plain", "SOPs", "t1", "m2"),
            RemoteDriveFile("id_new", "c.txt", "text/plain", "SOPs", "t3", "m4"),
        ]
        added, modified, renamed, unchanged, deleted = connector.compute_diff(remote, state)
        self.assertEqual([r.file_id for r in added], ["id_new"])
        self.assertEqual([r.file_id for r in modified], ["id_edit"])
        self.assertEqual([r.file_id for r in renamed], ["id_rename"])
        self.assertEqual(unchanged, ["id_same"])
        self.assertEqual(deleted, ["id_deleted"])


if __name__ == "__main__":
    unittest.main()
