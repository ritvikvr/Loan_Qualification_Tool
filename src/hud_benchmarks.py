"""
Public Benchmark Data Loader (Python)
Ingests external JSON datasets from the local `data/` directory:
1. data/hud_mfi.json  - HUD Median Family Income (MFI) Limits by Metropolitan Area
2. data/bls_oews.json - BLS Occupational Employment and Wage Statistics (OEWS) percentiles
"""

import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

with (DATA_DIR / "hud_mfi.json").open("r", encoding="utf-8") as f:
    HUD_MEDIAN_FAMILY_INCOME = json.load(f)

with (DATA_DIR / "bls_oews.json").open("r", encoding="utf-8") as f:
    BLS_OCCUPATIONS = json.load(f)
