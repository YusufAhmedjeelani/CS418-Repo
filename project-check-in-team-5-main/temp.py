from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from processing import (
    list_regions,
    list_places,
    process_place,
)


CST = ZoneInfo("America/Chicago")


def choose_from_list(prompt: str, options: list[str]) -> str:
    """Generic numbered menu for regions/places."""
    print(f"\n=== {prompt} ===")
    for i, opt in enumerate(options, start=1):
        print(f"{i}. {opt}")

    while True:
        choice = input("\nEnter a number: ").strip()
        if choice.isdigit():
            idx = int(choice)
            if 1 <= idx <= len(options):
                return options[idx - 1]
        print("Invalid choice, try again.")


def print_weather(weather: dict | None):
    """Pretty-print weather summary at the top (converted to CST)."""
    if not weather:
        print("\nWeather: (no weather data available)\n")
        return

    utc_dt = pd.to_datetime(weather["timestamp_utc"])
    if utc_dt.tzinfo is None:
        utc_dt = utc_dt.tz_localize("UTC")
    cst_dt = utc_dt.tz_convert(CST)

    print("\n=== WEATHER NEAR UIC ===")
    print(f"Forecast (CST) for :  {cst_dt.strftime('%Y-%m-%d %I:%M %p')}")
    print(f"Temp (°C):   {weather['temp_c']:.1f}")
    print(f"Precip (mm): {weather['precip_mm']:.2f}")
    print(f"Wind (m/s):  {weather['wind_mps']:.2f}")
    print(f"Code:        {weather['weather_code']}")
    print()


def print_options(options: list[dict]):
    """Pretty-print top commute options with CST times."""
    if not options:
        print("No commute options available.\n")
        return

    print("=== TOP COMMUTE OPTIONS ===")
    for i, opt in enumerate(options, start=1):
        print(f"\nOption {i}:")
        print(f"  Agency / Mode : {opt['agency']} / {opt['mode']}")
        print(f"  Route ID      : {opt['route_id']}")
        print(f"  From          : {opt['origin']}")
        print(f"  To            : {opt['destination']}")

        utc_dt = pd.to_datetime(opt["timestamp_utc"])
        if utc_dt.tzinfo is None:
            utc_dt = utc_dt.tz_localize("UTC")
        cst_dt = utc_dt.tz_convert(CST)

        print(f"  Departure (CST): {cst_dt.strftime('%Y-%m-%d %I:%M %p')}")
        print(f"  Travel time    : {opt['travel_time_min']:.1f} min")
        print(f"  Effective time : {opt['effective_time_min']:.1f} min")

        temp = opt.get("temp_c")
        precip = opt.get("precip_mm")
        wind = opt.get("wind_mps")

        if temp is not None and not pd.isna(temp):
            print(f"  Local temp     : {temp:.1f} °C")
        if precip is not None and not pd.isna(precip):
            print(f"  Local precip   : {precip:.2f} mm")
        if wind is not None and not pd.isna(wind):
            print(f"  Local wind     : {wind:.2f} m/s")
    print()


def main():
    regions = list_regions()
    if not regions:
        print("No regions found in locations/. Check your JSON files.")
        return

    region = choose_from_list("Select a REGION", regions)
    places = list_places(region)
    if not places:
        print(f"No places found for region '{region}'.")
        return

    place = choose_from_list(f"Select a PLACE in {region}", places)

    print(f"\nRunning processing for: {region} → {place}\n")

    weather, options, df_scored = process_place(region, place, k_top=5)

    print_weather(weather)
    print_options(options)


if __name__ == "__main__":
    main()
