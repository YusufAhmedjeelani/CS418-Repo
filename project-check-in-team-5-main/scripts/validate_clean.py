import sys
import pandas as pd
from pathlib import Path
from clients.clean_schema import REQUIRED_COLS, DTYPES

TARGETS = [
    "data/clean/cta_clean.csv",
    "data/clean/metra_clean.csv",
    "data/clean/weather_current.csv",
    "data/clean/weather_hourly.csv",
    "data/clean/tomtom_clean.csv",
    "data/clean/_all_clean_sources.csv",
]

def check_file(path: str) -> list[str]:
    errors = []
    p = Path(path)
    if not p.exists():
        return [f"{path}: missing file"]
    df = pd.read_csv(p)
    # columns
    missing = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing:
        errors.append(f"{path}: missing columns {missing}")
    # timestamp non-null if present
    if "timestamp_utc" in df.columns:
        nulls = df["timestamp_utc"].isna().sum()
        # allow empties, but if non-empty, expect few nulls
        if len(df) > 0 and nulls > 0:
            errors.append(f"{path}: {nulls} null timestamp_utc values")
    return errors

def main():
    errs = []
    for t in TARGETS:
        errs.extend(check_file(t))
    if errs:
        print("VALIDATION ERRORS:")
        for e in errs: print(" -", e)
        sys.exit(1)
    print("All clean CSVs pass basic validation ✅")

if __name__ == "__main__":
    main()
