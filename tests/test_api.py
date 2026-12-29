"""End-to-end API tests using ASGITransport / FastAPI routes against Nimbus sample data."""

import asyncio
from pathlib import Path
import tempfile
import unittest

from config import Settings
from main import create_app


class TestAPI(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        settings = Settings(
            storage_dir=root / "storage",
            drive_download_dir=root / "storage/drive_files",
            index_dir=root / "storage/index",
            sync_state_path=root / "storage/sync_state.json",
            embedding_provider="local_hash",
            llm_provider="extractive",
            min_similarity_score=0.0,
        )
        self.app = create_app(settings)
        self.service = self.app.state.rag_service

    def tearDown(self):
        self.tmp.cleanup()

    def test_sync_local_incremental_and_ask_flow(self):
        sample_dir = "data/nimbus_sample_data/drive_upload"

        # First sync indexes all valid files and records edge-case failures without crashing
        first = asyncio.run(self.service.sync_local(sample_dir, source="local"))
        self.assertEqual(first["status"], "completed")
        self.assertGreaterEqual(first["added"], 8)
        self.assertGreaterEqual(len(first["failed"]), 3)
        self.assertEqual(first["unsupported"], 1)  # Office_Photo.png

        # Second sync skips all unchanged files
        second = asyncio.run(self.service.sync_local(sample_dir, source="local"))
        self.assertEqual(second["added"], 0)
        self.assertEqual(second["modified"], 0)
        self.assertEqual(second["skipped_unchanged"], first["added"])

        # Query returns grounded answer + sources
        res1 = self.service.ask("What is our refund policy?", include_chunks=True)
        self.assertFalse(res1["cached"])
        self.assertTrue(len(res1["answer"]) > 20)
        self.assertTrue(any("Refund_Policy" in s for s in res1["sources"]))
        self.assertIsNotNone(res1["chunks"])

        # Repeat query hits cache
        res2 = self.service.ask("What is our refund policy?")
        self.assertTrue(res2["cached"])
        self.assertIsNone(res2["chunks"])

        # Metadata filter restricts results to HR folder
        hr_res = self.service.ask(
            "How many earned leaves does an intern get?",
            filters={"folder": "HR"},
        )
        self.assertTrue(any("Leave_Policy" in s for s in hr_res["sources"]))

        # Status reflects indexed docs and cache hit
        status = self.service.status()
        self.assertGreaterEqual(status["total_documents"], 8)
        self.assertGreaterEqual(status["cache_stats"]["hits"], 1)


if __name__ == "__main__":
    unittest.main()
