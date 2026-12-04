"""
Tier 3: Isolated PDF Paystub & W-2 Extractor + YTD Cross-Check.
Does not modify Tier 1 or Tier 2 modules; outputs standard IncomeItem objects
that feed directly into `loan_qualifier.evaluate_application()`.
"""

import re
from pathlib import Path
from typing import Dict, Any, List, Optional

from loan_qualifier import IncomeItem, DebtItem, evaluate_application


def extract_text_from_pdf(pdf_path: Path) -> str:
    """Extracts text from a PDF using pypdf if available, else pure-Python fallback."""
    try:
        import pypdf  # type: ignore
        reader = pypdf.PdfReader(str(pdf_path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except ImportError:
        raw = pdf_path.read_bytes().decode("latin-1", errors="ignore")
        # Extract text inside (...) Tj operators from uncompressed PDF streams
        matches = re.findall(r"\(([^()]*)\)\s*Tj", raw)
        return "\n".join(m.replace("\\(", "(").replace("\\)", ")").replace("\\\\", "\\") for m in matches)


def check_ytd_consistency(pay_per_period: float, periods_elapsed: int, ytd_gross: float, tolerance: float = 0.10) -> Dict[str, Any]:
    """
    Cross-checks YTD gross pay against pay_per_period * periods_elapsed.
    Flags if variance exceeds `tolerance` (default 10%).
    """
    expected_ytd = round(pay_per_period * periods_elapsed, 2)
    if expected_ytd <= 0:
        return {"consistent": False, "expected_ytd": expected_ytd, "variance_pct": None, "warning": "Expected YTD is $0; cannot verify."}

    variance_pct = abs(ytd_gross - expected_ytd) / expected_ytd
    consistent = variance_pct <= tolerance
    warning = None
    if not consistent:
        warning = (
            f"YTD Cross-Check Flag: Actual YTD (${ytd_gross:,.2f}) differs from expected "
            f"${expected_ytd:,.2f} ({periods_elapsed} periods × ${pay_per_period:,.2f}) by {variance_pct * 100:.1f}%."
        )
    return {
        "consistent": consistent,
        "expected_ytd": expected_ytd,
        "actual_ytd": ytd_gross,
        "variance_pct": round(variance_pct * 100, 2),
        "warning": warning,
    }


def parse_document_to_income(pdf_path: Path) -> Dict[str, Any]:
    """Parses a synthetic paystub or W-2 PDF into IncomeItem(s) and YTD check results."""
    text = extract_text_from_pdf(pdf_path)
    occ_match = re.search(r"Occupation:\s*(.+)", text)
    occupation = occ_match.group(1).strip() if occ_match else None

    # Check if W-2
    w2_match = re.search(r"Box 1 Wages[^:]*:\s*([\d,]+\.?\d*)", text, re.IGNORECASE)
    if w2_match:
        annual_wages = float(w2_match.group(1).replace(",", ""))
        return {
            "document_type": "W-2",
            "occupation": occupation,
            "income_items": [IncomeItem(type="base", amount=annual_wages, frequency="annual")],
            "ytd_check": None,
        }

    # Check if Paystub
    freq_match = re.search(r"Pay Frequency:\s*([a-zA-Z-]+)", text, re.IGNORECASE)
    period_match = re.search(r"Pay Period Number:\s*(\d+)", text, re.IGNORECASE)
    gross_match = re.search(r"Gross Pay Per Period:\s*([\d,]+\.?\d*)", text, re.IGNORECASE)
    ytd_match = re.search(r"YTD Gross Pay:\s*([\d,]+\.?\d*)", text, re.IGNORECASE)

    if freq_match and gross_match:
        freq = freq_match.group(1).strip().lower()
        gross = float(gross_match.group(1).replace(",", ""))
        ytd_check = None
        if period_match and ytd_match:
            periods = int(period_match.group(1))
            ytd = float(ytd_match.group(1).replace(",", ""))
            ytd_check = check_ytd_consistency(gross, periods, ytd)

        return {
            "document_type": "Paystub",
            "occupation": occupation,
            "income_items": [IncomeItem(type="base", amount=gross, frequency=freq)],
            "ytd_check": ytd_check,
        }

    raise ValueError(f"Could not recognize paystub or W-2 fields in {pdf_path.name}")


def evaluate_from_pdf(
    pdf_path: Path,
    debt_items: Optional[List[DebtItem]] = None,
    location: Optional[str] = None,
) -> Dict[str, Any]:
    """End-to-end Tier 3 helper: parses PDF, runs Tier 1/2 evaluation, and appends YTD check."""
    parsed = parse_document_to_income(pdf_path)
    result = evaluate_application(
        income_items=parsed["income_items"],
        debt_items=debt_items,
        occupation=parsed["occupation"],
        location=location,
    )
    result["document_type"] = parsed["document_type"]
    result["ytd_check"] = parsed["ytd_check"]
    if parsed["ytd_check"] and parsed["ytd_check"].get("warning"):
        result["warnings"].append(parsed["ytd_check"]["warning"])
    return result


def generate_report_pdf(result: Dict[str, Any], output_path: Path) -> Path:
    """
    Generates a 1-minute Underwriter Summary Report PDF directly from
    Tier 1 & Tier 2 `evaluate_application()` output (no hardcoded data).
    """
    from generate_sample_pdfs import _write_simple_pdf

    dti_str = f"{result['dti_percent']:.1f}%" if result.get("dti_percent") is not None else "N/A"
    lines = [
        "UNDERWRITER 1-MINUTE SUMMARY REPORT",
        f"Occupation: {result.get('occupation') or 'N/A'} | Location: {result.get('location') or 'N/A'}",
        f"Qualifying Monthly Income: ${result.get('total_qualifying_monthly_income', 0):,.2f}",
        f"Annualized Qualifying: ${result.get('annualized_qualifying_income', 0):,.2f}",
        f"Total Monthly Debt: ${result.get('total_monthly_debt', 0):,.2f} | DTI: {dti_str}",
        "--- Income Audit Trail ---",
    ]
    for item in result.get("breakdown", []):
        if item.get("valid"):
            lines.append(f"#{item['index']} [{item['type']}] {item['formula']}")
        else:
            lines.append(f"#{item['index']} [INVALID] {item.get('error', '')}")

    lines.append("--- Warnings & Flags ---")
    if result.get("warnings"):
        for w in result["warnings"]:
            lines.append(f"[FLAG] {w}")
    else:
        lines.append("[OK] No warnings or red flags.")

    _write_simple_pdf(output_path, lines)
    return output_path
