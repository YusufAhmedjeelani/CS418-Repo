import pandas as pd
from pathlib import Path

def show(title, path):
    p = Path(path)
    print(f"\n=== {title} ===")
    if not p.exists():
        print("(missing)")
        return
    df = pd.read_csv(p)
    if df.empty:
        print("(empty)")
        return
    # print a compact, readable view
    cols = ["timestamp_utc","agency","mode","route_id","origin","destination","travel_time_min","temp_c","precip_mm","wind_mps"]
    for _, r in df[cols].head(6).iterrows():
        print(f"- {r['agency']} {r['mode']} {str(r['route_id'])} "
              f"{str(r['origin'])} → {str(r['destination'])} "
              f"@ {r['timestamp_utc']}  (~{r['travel_time_min']} min)")

show("CTA (clean)", "data/clean/cta_clean.csv")
show("Metra (clean)", "data/clean/metra_clean.csv")
show("TomTom (clean)", "data/clean/tomtom_clean.csv")
show("Weather current (clean)", "data/clean/weather_current.csv")
show("Weather hourly (clean)", "data/clean/weather_hourly.csv")
show("ALL (merged)", "data/clean/_all_clean_sources.csv")
