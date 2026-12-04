"""Automated unit tests for Loan Income Qualification Engine (Python)."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import unittest
from loan_qualifier import IncomeItem, DebtItem, calculate_monthly_item, evaluate_application


class TestLoanQualifier(unittest.TestCase):
    def test_hourly_and_all_frequencies(self):
        self.assertEqual(calculate_monthly_item(IncomeItem("base", 30, "hourly", 40))["monthly_amount"], 5200.00)
        self.assertEqual(calculate_monthly_item(IncomeItem("base", 1000, "weekly"))["monthly_amount"], 4333.33)
        self.assertEqual(calculate_monthly_item(IncomeItem("base", 2000, "bi-weekly"))["monthly_amount"], 4333.33)
        self.assertEqual(calculate_monthly_item(IncomeItem("base", 2500, "semi-monthly"))["monthly_amount"], 5000.00)
        self.assertEqual(calculate_monthly_item(IncomeItem("base", 4000, "monthly"))["monthly_amount"], 4000.00)
        self.assertEqual(calculate_monthly_item(IncomeItem("base", 9000, "quarterly"))["monthly_amount"], 3000.00)
        self.assertEqual(calculate_monthly_item(IncomeItem("base", 120000, "annual"))["monthly_amount"], 10000.00)

    def test_rental_75_percent_factor(self):
        res = calculate_monthly_item(IncomeItem("rental", 2000, "monthly"))
        self.assertTrue(res["valid"])
        self.assertEqual(res["monthly_amount"], 1500.00)
        self.assertIn("75%", res["formula"])

    def test_bad_inputs_rejected(self):
        self.assertFalse(calculate_monthly_item(IncomeItem("base", -100, "monthly"))["valid"])
        self.assertFalse(calculate_monthly_item(IncomeItem("base", 100, "daily"))["valid"])
        self.assertFalse(calculate_monthly_item(IncomeItem("base", 25, "hourly", None))["valid"])

    def test_unusual_hours_flag(self):
        res = calculate_monthly_item(IncomeItem("base", 25, "hourly", 65))
        self.assertTrue(res["valid"])
        self.assertTrue(any("exceeds 60 hrs/wk" in w for w in res["warnings"]))

    def test_variable_income_averaging_and_declining_flag(self):
        growing = calculate_monthly_item(IncomeItem("bonus", year1_amount=12000, year2_amount=18000))
        self.assertEqual(growing["monthly_amount"], 1250.00)
        self.assertEqual(growing["warnings"], [])

        declining = calculate_monthly_item(IncomeItem("commission", year1_amount=24000, year2_amount=12000))
        self.assertEqual(declining["monthly_amount"], 1000.00)
        self.assertTrue(any("Declining" in w for w in declining["warnings"]))

    def test_dti_and_high_variable_flags(self):
        res = evaluate_application(
            income_items=[
                IncomeItem("base", 3000, "monthly"),
                IncomeItem("bonus", year1_amount=24000, year2_amount=24000),  # 2000/mo = 40% of 5000
            ],
            debt_items=[DebtItem("Mortgage", 2500)],  # 50% DTI
        )
        self.assertEqual(res["total_qualifying_monthly_income"], 5000.00)
        self.assertEqual(res["dti_percent"], 50.0)
        self.assertTrue(any("High variable income" in w for w in res["warnings"]))
        self.assertTrue(any("High DTI" in w for w in res["warnings"]))

    def test_hud_and_bls_benchmark_flags(self):
        res = evaluate_application(
            income_items=[IncomeItem("base", 250000, "annual")],
            occupation="Registered Nurse",
            location="Phoenix-Mesa-Chandler, AZ",
        )
        self.assertTrue(any("above 90th percentile" in w for w in res["warnings"]))
        self.assertTrue(any("HUD Median Family Income" in w for w in res["warnings"]))


if __name__ == "__main__":
    unittest.main()
