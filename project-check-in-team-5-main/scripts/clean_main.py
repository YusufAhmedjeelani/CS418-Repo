import os
import pandas as pd

from clients.clean_cta import clean_cta_from_function
from clients.clean_metra import clean_metra_from_function
from clients.clean_weather import clean_openweather_current, clean_openweather_hourly
from clients.clean_tomtom import clean_tomtom_from_function
from clients.clean_schema import REQUIRED_COLS  

def run():
    os.makedirs("data/clean", exist_ok=True)

    # CTA (Clark/Lake)
    df_cta = clean_cta_from_function(mapid=40380, route=None, max_results=8)
    df_cta.to_csv("data/clean/cta_clean.csv", index=False)

    # Metra (HOMEWOOD inbound on ME)
    df_metra = clean_metra_from_function(origin_stop_id="HOMEWOOD", line="ME", limit=5)
    df_metra.to_csv("data/clean/metra_clean.csv", index=False)

    # OpenWeather (UIC area)
    LAT, LON = 41.8708, -87.6505
    df_w_now = clean_openweather_current(LAT, LON)
    df_w_hr  = clean_openweather_hourly(LAT, LON, hours=6)
    df_w_now.to_csv("data/clean/weather_current.csv", index=False)
    df_w_hr.to_csv("data/clean/weather_hourly.csv", index=False)

    # TomTom (UIC → Millennium Park)
    df_tom = clean_tomtom_from_function(41.8708, -87.6505, 41.8826, -87.6226)
    df_tom.to_csv("data/clean/tomtom_clean.csv", index=False)

    # Combined (safe concat only non-empty frames)
    frames = [df_cta, df_metra, df_w_now, df_w_hr, df_tom]
    frames = [f for f in frames if not f.empty]
    if frames:
        df_all = pd.concat(frames, ignore_index=True)
    else:
        df_all = pd.DataFrame(columns=REQUIRED_COLS)

    # SAVE the merged CSV 
    df_all.to_csv("data/clean/_all_clean_sources.csv", index=False)

    print("Saved:")
    for p in [
        "data/clean/cta_clean.csv",
        "data/clean/metra_clean.csv",
        "data/clean/weather_current.csv",
        "data/clean/weather_hourly.csv",
        "data/clean/tomtom_clean.csv",
        "data/clean/_all_clean_sources.csv",
    ]:
        print(" -", p)

    print("\nRow counts:",
          { "cta": len(df_cta), "metra": len(df_metra),
            "weather_now": len(df_w_now), "weather_hourly": len(df_w_hr),
            "tomtom": len(df_tom), "all": len(df_all) })

if __name__ == "__main__":
    run()
