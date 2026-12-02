import unittest

import pymupdf

from fuzzy import evaluate
from pdf_report import build_pdf


class PdfTests(unittest.TestCase):
    def test_pdf_matches_submitted_result(self):
        for inputs in [dict(durasi=8, latensi=10, terbangun=0, kantuk=0),
                       dict(durasi=6, latensi=22, terbangun=1, kantuk=3),
                       dict(durasi=3, latensi=90, terbangun=8, kantuk=10)]:
            result = {"timestamp_utc": "2026-11-17T12:00:00+00:00", **evaluate(inputs).to_dict()}
            payload = build_pdf(result)
            self.assertTrue(payload.startswith(b"%PDF-"))
            with pymupdf.open(stream=payload, filetype="pdf") as doc:
                text = "\n".join(page.get_text() for page in doc)
                self.assertGreaterEqual(len(doc), 2)
                self.assertIn(f"{result['score']:.2f} / 100", text)
                self.assertIn(result["category"], text)
                self.assertIn("belum divalidasi", text)
                self.assertIn("12:00:00", text)
                for rule in result["active_rules"]:
                    self.assertIn(rule["id"], text)
                for i, page in enumerate(doc):
                    self.assertIn(f"Halaman {i+1} / {len(doc)}", page.get_text())


if __name__ == "__main__":
    unittest.main()
