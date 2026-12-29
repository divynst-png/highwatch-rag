"""Tests for document loading and text cleaning (including Nimbus edge cases)."""

from pathlib import Path
import unittest

from processing.document_loader import load_document
from processing.text_cleaner import clean_text

SAMPLE_ROOT = Path("data/nimbus_sample_data/drive_upload")


class TestProcessing(unittest.TestCase):
    def test_clean_text_normalizes_whitespace_and_hyphens(self):
        raw = "Hello\x00world\r\ncompli-\nance   policy\n\n\n\nNext\tline"
        cleaned = clean_text(raw)
        self.assertEqual(cleaned, "Hello world\ncompliance policy\n\nNext line")

    def test_load_pdf_refund_policy(self):
        doc = load_document(SAMPLE_ROOT / "Policies/Refund_Policy.pdf", SAMPLE_ROOT)
        self.assertIsNotNone(doc)
        self.assertEqual(doc["file_name"], "Refund_Policy.pdf")
        self.assertEqual(doc["folder"], "Policies")
        self.assertEqual(doc["file_type"], ".pdf")
        self.assertTrue(len(doc["text"]) > 100)

    def test_load_docx_compliance_policy(self):
        doc = load_document(SAMPLE_ROOT / "Policies/Compliance_Policy.docx", SAMPLE_ROOT)
        self.assertIsNotNone(doc)
        self.assertEqual(doc["file_name"], "Compliance_Policy.docx")
        self.assertTrue(len(doc["text"]) > 100)

    def test_load_latin1_txt_fallback(self):
        doc = load_document(SAMPLE_ROOT / "Edge_Cases/Cafeteria_Notice_latin1.txt", SAMPLE_ROOT)
        self.assertIsNotNone(doc)
        self.assertTrue(len(doc["text"]) > 0)

    def test_unsupported_image_returns_none(self):
        doc = load_document(SAMPLE_ROOT / "Edge_Cases/Office_Photo.png", SAMPLE_ROOT)
        self.assertIsNone(doc)

    def test_empty_txt_raises(self):
        with self.assertRaises(ValueError):
            load_document(SAMPLE_ROOT / "Edge_Cases/Empty_Notes.txt", SAMPLE_ROOT)

    def test_encrypted_pdf_raises(self):
        with self.assertRaises(ValueError):
            load_document(SAMPLE_ROOT / "Edge_Cases/Board_Minutes_Locked.pdf", SAMPLE_ROOT)

    def test_corrupt_pdf_raises(self):
        with self.assertRaises(ValueError):
            load_document(SAMPLE_ROOT / "Edge_Cases/Corrupt_Report.pdf", SAMPLE_ROOT)

    def test_scanned_pdf_raises_no_text(self):
        with self.assertRaises(ValueError):
            load_document(SAMPLE_ROOT / "Edge_Cases/Vendor_Agreement_Scanned.pdf", SAMPLE_ROOT)


if __name__ == "__main__":
    unittest.main()
