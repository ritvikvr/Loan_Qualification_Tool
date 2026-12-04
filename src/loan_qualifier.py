"""
Loan Income Qualification Engine (Python)
Implements Tier 1 & Tier 2 income normalization, underwriting adjustments,
DTI calculation, HUD MFI + BLS OEWS benchmark checks, and audit trail.
"""

from dataclasses import dataclass
from typing import List, Optional, Dict, Any

from hud_benchmarks import HUD_MEDIAN_FAMILY_INCOME, BLS_OCCUPATIONS

VALID_TYPES = {"base", "overtime", "bonus", "commission", "rental", "other"}
VALID_FREQUENCIES = {
    "hourly",
    "weekly",
    "bi-weekly",
    "semi-monthly",
    "monthly",
    "quarterly",
    "annual",
}
VARIABLE_TYPES = {"overtime", "bonus", "commission"}
RENTAL_QUALIFYING_FACTOR = 0.75


@dataclass
class IncomeItem:
    type: str
    amount: float = 0.0
    frequency: str = "monthly"
    hours_per_week: Optional[float] = 40.0
    year1_amount: Optional[float] = None  # Prior year (for 24-mo variable avg)
    year2_amount: Optional[float] = None  # Most recent year


@dataclass
class DebtItem:
    name: str
    amount: float


def calculate_monthly_item(item: IncomeItem) -> Dict[str, Any]:
    itype = (item.type or "").strip().lower()
    freq = (item.frequency or "").strip().lower()
    warnings: List[str] = []

    if itype not in VALID_TYPES:
        return {"valid": False, "monthly_amount": 0.0, "formula": "", "error": f"Unknown income type: '{item.type}'", "warnings": []}

    # 2-year variable income averaging for overtime, bonus, commission
    if itype in VARIABLE_TYPES and item.year1_amount is not None and item.year2_amount is not None:
        y1 = float(item.year1_amount)
        y2 = float(item.year2_amount)
        if y1 < 0 or y2 < 0:
            return {"valid": False, "monthly_amount": 0.0, "formula": "", "error": "2-year history amounts must be non-negative.", "warnings": []}
        if y1 == 0 and y2 == 0:
            warnings.append(f"Zero {itype} income entered.")
        if y2 < y1:
            monthly = round(y2 / 12.0, 2)
            warnings.append(f"Declining {itype} income (Yr2 ${y2:,.2f} < Yr1 ${y1:,.2f}): using most recent year only.")
            return {
                "valid": True,
                "type": itype,
                "monthly_amount": monthly,
                "formula": f"${y2:,.2f} (most recent yr) / 12 mos = ${monthly:,.2f}/mo",
                "warnings": warnings,
            }
        monthly = round((y1 + y2) / 24.0, 2)
        return {
            "valid": True,
            "type": itype,
            "monthly_amount": monthly,
            "formula": f"(${y1:,.2f} yr1 + ${y2:,.2f} yr2) / 24 mos = ${monthly:,.2f}/mo",
            "warnings": warnings,
        }

    if freq not in VALID_FREQUENCIES:
        return {"valid": False, "monthly_amount": 0.0, "formula": "", "error": f"Unknown frequency: '{item.frequency}'", "warnings": []}

    amt = float(item.amount)
    if amt < 0:
        return {"valid": False, "monthly_amount": 0.0, "formula": "", "error": "Amount must be non-negative.", "warnings": []}
    if amt == 0:
        warnings.append(f"Zero {itype} income entered.")

    if freq == "hourly":
        if item.hours_per_week is None or item.hours_per_week <= 0:
            return {"valid": False, "monthly_amount": 0.0, "formula": "", "error": "Hours per week is required and must be > 0 for hourly pay.", "warnings": []}
        hrs = float(item.hours_per_week)
        if hrs > 60:
            warnings.append(f"Unusual hours: {hrs} hrs/wk exceeds 60 hrs/wk.")
        raw_monthly = (amt * hrs * 52.0) / 12.0
        formula = f"${amt:,.2f}/hr * {hrs:g} hrs/wk * 52 wks / 12 mos = ${raw_monthly:,.2f}/mo"
    elif freq == "weekly":
        raw_monthly = (amt * 52.0) / 12.0
        formula = f"${amt:,.2f}/wk * 52 wks / 12 mos = ${raw_monthly:,.2f}/mo"
    elif freq == "bi-weekly":
        raw_monthly = (amt * 26.0) / 12.0
        formula = f"${amt:,.2f}/bi-wk * 26 periods / 12 mos = ${raw_monthly:,.2f}/mo"
    elif freq == "semi-monthly":
        raw_monthly = amt * 2.0
        formula = f"${amt:,.2f}/semi-mo * 2 = ${raw_monthly:,.2f}/mo"
    elif freq == "monthly":
        raw_monthly = amt
        formula = f"${amt:,.2f}/mo * 1 = ${raw_monthly:,.2f}/mo"
    elif freq == "quarterly":
        raw_monthly = amt / 3.0
        formula = f"${amt:,.2f}/qtr / 3 mos = ${raw_monthly:,.2f}/mo"
    else:  # annual
        raw_monthly = amt / 12.0
        formula = f"${amt:,.2f}/yr / 12 mos = ${raw_monthly:,.2f}/mo"

    if itype == "rental":
        qualifying = round(raw_monthly * RENTAL_QUALIFYING_FACTOR, 2)
        formula += f" * 75% (25% vacancy/maintenance) = ${qualifying:,.2f}/mo"
    else:
        qualifying = round(raw_monthly, 2)

    return {
        "valid": True,
        "type": itype,
        "monthly_amount": qualifying,
        "formula": formula,
        "warnings": warnings,
    }


def evaluate_application(
    income_items: List[IncomeItem],
    debt_items: Optional[List[DebtItem]] = None,
    occupation: Optional[str] = None,
    location: Optional[str] = None,
) -> Dict[str, Any]:
    if not income_items:
        return {"valid": False, "errors": ["At least one income item is required."]}

    breakdown = []
    errors = []
    warnings: List[str] = []
    total_monthly = 0.0
    variable_monthly = 0.0
    annual_base_pay = 0.0

    for idx, item in enumerate(income_items, start=1):
        res = calculate_monthly_item(item)
        res["index"] = idx
        breakdown.append(res)
        if not res["valid"]:
            errors.append(f"Item #{idx}: {res['error']}")
        else:
            total_monthly += res["monthly_amount"]
            if res["type"] in VARIABLE_TYPES:
                variable_monthly += res["monthly_amount"]
            if res["type"] == "base":
                annual_base_pay += res["monthly_amount"] * 12.0
            warnings.extend(res["warnings"])

    total_monthly = round(total_monthly, 2)
    annualized_income = round(total_monthly * 12.0, 2)

    if total_monthly > 0 and (variable_monthly / total_monthly) > 0.35:
        pct = (variable_monthly / total_monthly) * 100.0
        warnings.append(f"High variable income: {pct:.1f}% of qualifying income is overtime/bonus/commission (> 35%).")

    # DTI calculation
    total_debt = 0.0
    dti_percent: Optional[float] = None
    if debt_items:
        for idx, d in enumerate(debt_items, start=1):
            if d.amount < 0:
                errors.append(f"Debt #{idx} ({d.name}): amount must be non-negative.")
            else:
                total_debt += float(d.amount)
        total_debt = round(total_debt, 2)
        if total_monthly > 0:
            dti_percent = round((total_debt / total_monthly) * 100.0, 2)
            if dti_percent > 45.0:
                warnings.append(f"High DTI ({dti_percent:.1f}%): exceeds 45.0% underwriting threshold.")
        else:
            warnings.append("Cannot compute DTI: qualifying monthly income is $0.")

    # Benchmark checks (BLS OEWS + HUD MFI)
    bls = BLS_OCCUPATIONS.get(occupation) if occupation else None
    hud_mfi = HUD_MEDIAN_FAMILY_INCOME.get(location) if location else None

    if bls and annual_base_pay > 0:
        if annual_base_pay < bls["p10"]:
            warnings.append(f"Benchmark Outlier: Annual base pay (${annual_base_pay:,.0f}) is below 10th percentile (${bls['p10']:,}) for {occupation}.")
        elif annual_base_pay < bls["p25"]:
            warnings.append(f"Benchmark Outlier: Annual base pay (${annual_base_pay:,.0f}) is below 25th percentile (${bls['p25']:,}) for {occupation}.")
        elif annual_base_pay > bls["p90"]:
            warnings.append(f"Benchmark Outlier: Annual base pay (${annual_base_pay:,.0f}) is above 90th percentile (${bls['p90']:,}) for {occupation}.")

    if hud_mfi and annual_base_pay > hud_mfi * 2:
        warnings.append(f"HUD MFI Outlier: Annual base pay (${annual_base_pay:,.0f}) is more than 2x HUD Median Family Income (${hud_mfi:,}) for {location}.")

    return {
        "valid": len(errors) == 0,
        "total_qualifying_monthly_income": total_monthly,
        "annualized_qualifying_income": annualized_income,
        "total_monthly_debt": total_debt,
        "dti_percent": dti_percent,
        "annual_base_pay": round(annual_base_pay, 2),
        "occupation": occupation,
        "location": location,
        "hud_mfi": hud_mfi,
        "bls_benchmark": bls,
        "breakdown": breakdown,
        "warnings": warnings,
        "errors": errors,
    }
