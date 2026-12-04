"""Automated unit tests for Tier 3 (PDF Extractor + YTD Cross-Check)."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import unittest

from generate_sample_pdfs import generate_all
from pdf_extractor import check_ytd_consistency, parse_document_to_income, evaluate_from_pdf, generate_report_pdf


class TestTier3PDFExtractor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        generate_all()
        cls.samples_dir = Path(__file__).resolve().parent.parent / "samples"

    def test_paystub_extraction_and_ytd_pass(self):
        res = evaluate_from_pdf(self.samples_dir / "sample_paystub.pdf", location="Chicago-Naperville-Elgin, IL")
        self.assertTrue(res["valid"])
        self.assertEqual(res["document_type"], "Paystub")
        # 3300 bi-weekly * 26 / 12 = 7150.00
        self.assertEqual(res["total_qualifying_monthly_income"], 7150.00)
        self.assertTrue(res["ytd_check"]["consistent"])

    def test_w2_extraction(self):
        parsed = parse_document_to_income(self.samples_dir / "sample_w2.pdf")
        self.assertEqual(parsed["document_type"], "W-2")
        self.assertEqual(parsed["occupation"], "Software Developer")
        self.assertEqual(parsed["income_items"][0].amount, 132000.00)

    def test_ytd_cross_check_flags_mismatch(self):
        check = check_ytd_consistency(pay_per_period=3000.0, periods_elapsed=10, ytd_gross=20000.0)
        self.assertFalse(check["consistent"])
        self.assertIn("YTD Cross-Check Flag", check["warning"])

    def test_generate_report_pdf_from_tier1_tier2_output(self):
        res = evaluate_from_pdf(self.samples_dir / "sample_paystub.pdf", location="Chicago-Naperville-Elgin, IL")
        out_pdf = self.samples_dir / "underwriter_report.pdf"
        generate_report_pdf(res, out_pdf)
        self.assertTrue(out_pdf.exists())
        self.assertGreater(out_pdf.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
