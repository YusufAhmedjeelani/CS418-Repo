import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parents[1]))

from pathlib import Path
from clients.clean_cta import clean_cta_from_function

df = clean_cta_from_function(mapid=40380, route="Blue", max_results=8)

print("OK ✅  rows:", len(df))
print(df.head(8).to_string(index=False))
print("\nColumns:", list(df.columns))
print("\nNull counts:", {k:int(v) for k,v in df.isna().sum().to_dict().items()})

Path("data/clean").mkdir(parents=True, exist_ok=True)
df.to_csv("data/clean/cta_clean.csv", index=False)
print("\nSaved -> data/clean/cta_clean.csv")
