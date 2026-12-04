# Loan Income Qualification Tool

A loan underwriting tool that normalizes an applicant's income across pay frequencies, calculates Debt-to-Income (DTI), checks base pay against public benchmarks, and produces a 1-minute underwriter summary report.

---

## 1. How to Run

### Option A: Python (General-Purpose Engine + CLI)
Requires Python 3.8+ (standard library only, no `pip install` needed).

- **Use in your own Python code** (works with any income items, debts, occupation, location, or PDF):
  ```python
  from src.loan_qualifier import IncomeItem, DebtItem, evaluate_application

  result = evaluate_application(
      income_items=[IncomeItem("base", 85000, "annual"), IncomeItem("rental", 1800, "monthly")],
      debt_items=[DebtItem("Mortgage", 2200)],
      occupation="Registered Nurse",
      location="Chicago-Naperville-Elgin, IL",
  )
  ```
- **Run sample CLI presets** (for quick demonstration):
  ```bash
  python src/cli.py --preset nurse
  python src/cli.py --preset nurse --json
  ```
- **Run all automated tests (Tier 1, 2 & 3 — 11 tests)**:
  ```bash
  python -m unittest discover -s tests
  ```

### Option B: Web App (Zero-Dependency Browser UI)
- Open `web/index.html` in any modern web browser to use the interactive calculator, switch presets, and print/save the 1-minute Underwriter Summary Report as PDF.
- Open `web/tests.html` in any modern web browser to run the 10 automated browser tests.

---

## 2. Benchmark Sources Used
- **HUD Median Family Income (MFI) Limits**: Median family income by metropolitan area (`hud_benchmarks.py`).
- **BLS Occupational Employment and Wage Statistics (OEWS)**: Annual wage percentiles (`p10`, `p25`, `p50`, `p75`, `p90`) by occupation (`hud_benchmarks.py`, `benchmarks.js`).
- **US Census American Community Survey (ACS)**: Median household income by location (`benchmarks.js`).

---

## 3. Conversion Formulas & Assumptions
- **Pay Frequency Conversion Formulas**:
  - `hourly`: `amount * hours_per_week * 52 / 12` (default 40 hrs/wk; flags `> 60` hrs/wk)
  - `weekly`: `amount * 52 / 12`
  - `bi-weekly`: `amount * 26 / 12`
  - `semi-monthly`: `amount * 2`
  - `monthly`: `amount * 1`
  - `quarterly` *(Python)*: `amount / 3`
  - `annual`: `amount / 12`
- **Rental Income**: Applies a standard **75% qualifying factor** (`monthly_amount * 0.75`, i.e., 25% vacancy and maintenance allowance) in the Python engine.
- **Variable Income (`overtime`, `bonus`, `commission`)**:
  - Growing or flat (`year2 >= year1`): `(year1 + year2) / 24` (24-month average)
  - Declining (`year2 < year1`): `year2 / 12` (most recent year only, flagged as declining)
  - Flags if variable income exceeds **35%** of total qualifying monthly income.
- **DTI**: Calculated as `total_monthly_debt / qualifying_monthly_income`; flags DTI **above 45%**.
- **Benchmark Outliers**: Flags annual base pay below `p10` (or `p25` in Python), above `p90`, or greater than **2×** the local HUD/ACS median.
- **Offline Reference Data**: Benchmark values are embedded locally so the tool works offline without API keys.

---

## 4. How Far We Got
- **Tier 1 (Must have)**: **Complete** — All income types, frequencies, hourly hours validation, formula audit trail, bad-input rejection, and automated tests.
- **Tier 2 (Should have)**: **Complete** — 24-month variable income averaging with declining-income detection, DTI calculation (`> 45%` flag), BLS/HUD/ACS benchmark checks, and 1-minute Underwriter Summary Report (CLI + printable HTML).
- **Tier 3 (Stretch)**: **Complete (Isolated)** —
  - `generate_sample_pdfs.py` generates synthetic, made-up paystub and W-2 PDFs in `samples/` with zero external dependencies.
  - `pdf_extractor.py` extracts income fields from paystubs/W-2s, auto-fills `IncomeItem`s for `evaluate_application()`, and runs a **YTD Gross Pay Cross-Check** (`expected_ytd = pay_per_period * periods_elapsed`, flagging `> 10%` variance).
  - **Why underwriters value this**: It catches altered paystubs, mid-year pay cuts/raises, or unpaid leave that a single pay-period amount would hide.
  - Run Tier 3 tests: `python -m unittest test_pdf_extractor.py`.
