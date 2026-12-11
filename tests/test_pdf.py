from io import BytesIO
import unittest

from pypdf import PdfWriter

from evaluate import evaluate
from rag import pdf_pages


class PdfTests(unittest.TestCase):
    def test_pdf_benchmark(self):
        summary = evaluate()["summary"]
        self.assertEqual(summary["supported"], 10)
        self.assertEqual(summary["correct_abstentions"], 5)
        self.assertEqual(summary["unsupported"], 0)

    def test_invalid_encrypted_and_blank_pdf(self):
        for content in (b"not a PDF", b"%PDF-1.7 broken"):
            with self.assertRaises(ValueError):
                pdf_pages(content)
        for encrypted, message in ((False, "No searchable text"), (True, "unlocked copy")):
            writer = PdfWriter()
            writer.add_blank_page(width=200, height=200)
            if encrypted:
                writer.encrypt("test-only")
            data = BytesIO()
            writer.write(data)
            with self.assertRaisesRegex(ValueError, message):
                pdf_pages(data.getvalue())
