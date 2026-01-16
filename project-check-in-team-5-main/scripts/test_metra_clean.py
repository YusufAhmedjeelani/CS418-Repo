import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parents[1]))

from clients.clean_metra import clean_metra_from_function

df = clean_metra_from_function(origin_stop_id="HOMEWOOD", line="ME", limit=5)
print("OK ✅  rows:", len(df))
print(df.head(5).to_string(index=False))
print("\nColumns:", list(df.columns))
print("\nNull counts:", {k:int(v) for k,v in df.isna().sum().to_dict().items()})

from pathlib import Path
Path("data/clean").mkdir(parents=True, exist_ok=True)
df.to_csv("data/clean/metra_clean.csv", index=False)
print("\nSaved -> data/clean/metra_clean.csv")