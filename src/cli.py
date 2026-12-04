"""
CLI & Sample Presets for the Loan Income Qualification Tool.
Usage:
  python cli.py --preset nurse
  python cli.py --preset technician --json
  python cli.py --preset engineer
"""

import argparse
import json
from loan_qualifier import IncomeItem, DebtItem, evaluate_application

PRESETS = {
    "nurse": {
        "occupation": "Registered Nurse",
        "location": "Chicago-Naperville-Elgin, IL",
        "income": [
            IncomeItem(type="base", amount=42.0, frequency="hourly", hours_per_week=36),
            IncomeItem(type="overtime", year1_amount=6500, year2_amount=8200),
        ],
        "debts": [DebtItem("Mortgage", 1800), DebtItem("Student Loan", 320)],
    },
    "technician": {
        "occupation": "Electrician",
        "location": "Phoenix-Mesa-Chandler, AZ",
        "income": [
            IncomeItem(type="base", amount=32.0, frequency="hourly", hours_per_week=40),
            IncomeItem(type="bonus", year1_amount=6000, year2_amount=4000),
        ],
        "debts": [DebtItem("Rent", 1650), DebtItem("Auto Loan", 480)],
    },
    "engineer": {
        "occupation": "Software Developer",
        "location": "Austin-Round Rock-Georgetown, TX",
        "income": [
            IncomeItem(type="base", amount=130000, frequency="annual"),
            IncomeItem(type="rental", amount=2000, frequency="monthly"),
        ],
        "debts": [DebtItem("Proposed Mortgage", 3100), DebtItem("Auto Loan", 400)],
    },
}


def print_summary(result: dict) -> None:
    print("=" * 68)
    print("UNDERWRITER 1-MINUTE SUMMARY REPORT")
    print("=" * 68)
    print(f"Occupation: {result['occupation'] or 'N/A'} | Location: {result['location'] or 'N/A'}")
    print(f"Qualifying Monthly Income : ${result['total_qualifying_monthly_income']:,.2f}")
    print(f"Annualized Qualifying     : ${result['annualized_qualifying_income']:,.2f}")
    print(f"Total Monthly Debt        : ${result['total_monthly_debt']:,.2f}")
    dti_str = f"{result['dti_percent']:.1f}%" if result["dti_percent"] is not None else "N/A"
    print(f"Debt-to-Income (DTI)      : {dti_str}")
    if result["hud_mfi"]:
        print(f"HUD Median Family Income  : ${result['hud_mfi']:,}/yr")
    if result["bls_benchmark"]:
        b = result["bls_benchmark"]
        print(f"BLS OEWS Percentiles      : p25=${b['p25']:,} | p50=${b['p50']:,} | p75=${b['p75']:,} | p90=${b['p90']:,}")

    print("\n--- Income Audit Trail ---")
    for item in result["breakdown"]:
        if item["valid"]:
            print(f"  #{item['index']} [{item['type']}] {item['formula']}")
        else:
            print(f"  #{item['index']} [INVALID] {item['error']}")

    print("\n--- Underwriting Warnings & Flags ---")
    if result["errors"]:
        for e in result["errors"]:
            print(f"  [ERROR] {e}")
    if result["warnings"]:
        for w in result["warnings"]:
            print(f"  [FLAG]  {w}")
    if not result["errors"] and not result["warnings"]:
        print("  [OK]    No warnings or red flags.")
    print("=" * 68)


def main() -> None:
    parser = argparse.ArgumentParser(description="Loan Income Qualification Tool")
    parser.add_argument("--preset", choices=PRESETS.keys(), default="nurse", help="Sample applicant preset")
    parser.add_argument("--json", action="store_true", help="Output full JSON record")
    args = parser.parse_args()

    p = PRESETS[args.preset]
    result = evaluate_application(p["income"], p["debts"], p["occupation"], p["location"])
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print_summary(result)


if __name__ == "__main__":
    main()
