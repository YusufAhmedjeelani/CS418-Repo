import os
import pandas as pd

from clients.clean_schema import REQUIRED_COLS
from clients.clean_cta import clean_cta_from_function
from clients.clean_metra import clean_metra_from_function
from clients.clean_weather import clean_openweather_current, clean_openweather_hourly
from clients.clean_tomtom import clean_tomtom_from_function

def run():
    os.makedirs("data/clean/sweeps", exist_ok=True)

    # CTA (mix of stations & lines)
    cta_cases = [
        {"name": "clarklake_all", "mapid": 40380, "route": None},
        {"name": "clarklake_blue", "mapid": 40380, "route": "Blue"},
        {"name": "roosevelt_red", "mapid": 41400, "route": "Red"},   # Roosevelt
    ]
    cta_frames = []
    for case in cta_cases:
        df = clean_cta_from_function(case["mapid"], case["route"], max_results=10)
        df.to_csv(f"data/clean/sweeps/cta_{case['name']}.csv", index=False)
        if not df.empty:
            cta_frames.append(df)

    # Metra (couple of stations on ME line)
    metra_cases = [
        {"name": "homewood_me", "origin_stop_id": "HOMEWOOD", "line": "ME"},
        {"name": "MARKHAM_me_alias", "origin_stop_id": "HOMEWOOD", "line": "ME"},  # alias example if supported
    ]
    metra_frames = []
    for case in metra_cases:
        df = clean_metra_from_function(case["origin_stop_id"], line=case["line"], limit=6)
        df.to_csv(f"data/clean/sweeps/metra_{case['name']}.csv", index=False)
        if not df.empty:
            metra_frames.append(df)

    # Weather (a few Chicago-ish points)
    wx_cases = [
        {"name": "uic", "lat": 41.8708, "lon": -87.6505},
        {"name": "millennium", "lat": 41.8826, "lon": -87.6226},
    ]
    w_frames = []
    for case in wx_cases:
        now = clean_openweather_current(case["lat"], case["lon"])
        hr  = clean_openweather_hourly(case["lat"], case["lon"], hours=6)
        now.to_csv(f"data/clean/sweeps/wx_current_{case['name']}.csv", index=False)
        hr.to_csv(f"data/clean/sweeps/wx_hourly_{case['name']}.csv", index=False)
        if not now.empty: w_frames.append(now)
        if not hr.empty:  w_frames.append(hr)

    # TomTom (a couple of origin→dest pairs)
    tom_cases = [
        {"name": "uic_to_millennium", "o": (41.8708, -87.6505), "d": (41.8826, -87.6226)},
        {"name": "uic_to_ohare",      "o": (41.8708, -87.6505), "d": (41.9742, -87.9073)},
    ]
    tom_frames = []
    for case in tom_cases:
        df = clean_tomtom_from_function(*case["o"], *case["d"])
        df.to_csv(f"data/clean/sweeps/tomtom_{case['name']}.csv", index=False)
        if not df.empty:
            tom_frames.append(df)

    # combined sweep
    frames = [*cta_frames, *metra_frames, *w_frames, *tom_frames]
    df_all = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=REQUIRED_COLS)
    df_all.to_csv("data/clean/sweeps/_all_sweeps.csv", index=False)

    print("Sweep saved to data/clean/sweeps; rows:",
          {"cta": sum(len(f) for f in cta_frames),
           "metra": sum(len(f) for f in metra_frames),
           "weather": sum(len(f) for f in w_frames),
           "tomtom": sum(len(f) for f in tom_frames),
           "all": len(df_all)})

if __name__ == "__main__":
    run()
