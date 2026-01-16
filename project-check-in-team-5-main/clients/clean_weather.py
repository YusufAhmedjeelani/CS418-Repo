import os
import math
import numpy as np
import pandas as pd
import requests

from clients.clean_schema import REQUIRED_COLS, ensure_all_columns, to_utc_15min, coerce_dtypes

OW_KEY = os.getenv("OPENWEATHER_API_KEY")

def _empty() -> pd.DataFrame:
    return ensure_all_columns(pd.DataFrame(columns=REQUIRED_COLS))

def _ow_now(lat: float, lon: float):
    if not OW_KEY:
        return None
    try:
        r = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={"lat": lat, "lon": lon, "appid": OW_KEY, "units": "metric"},
            timeout=15,
        )
        r.raise_for_status()
        return r.json()
    except Exception:
        return None

def _ow_hourly(lat: float, lon: float):
    if not OW_KEY:
        return None
    try:
        r = requests.get(
            "https://api.openweathermap.org/data/2.5/forecast",
            params={"lat": lat, "lon": lon, "appid": OW_KEY, "units": "metric", "cnt": 3},
            timeout=15,
        )
        r.raise_for_status()
        data = r.json()
        # reshape into a OneCall-like {"hourly": [...]}
        hourly = []
        for item in (data.get("list") or [])[:3]:
            hourly.append({
                "dt": item.get("dt"),
                "temp": (item.get("main") or {}).get("temp"),
                "wind_speed": (item.get("wind") or {}).get("speed"),
                "weather": item.get("weather"),
                "rain": item.get("rain"),
                "snow": item.get("snow"),
            })
        return {"hourly": hourly}
    except Exception:
        return None

def _extract_weather_fields(obj: dict):
    temp_c = None
    wind_mps = None
    precip_mm = 0.0
    code = None

    main = obj.get("main") or {}
    if "temp" in main:
        temp_c = float(main["temp"])
    wind = obj.get("wind") or {}
    if "speed" in wind:
        wind_mps = float(wind["speed"])

    if "temp" in obj and temp_c is None and isinstance(obj["temp"], (int, float)):
        temp_c = float(obj["temp"])
    if "wind_speed" in obj and wind_mps is None:
        wind_mps = float(obj["wind_speed"])

    rain = obj.get("rain") or {}
    snow = obj.get("snow") or {}
    if isinstance(rain, dict):
        precip_mm = float(rain.get("1h", rain.get("3h", 0.0)))
    if isinstance(snow, dict):
        precip_mm += float(snow.get("1h", snow.get("3h", 0.0)))

    w = obj.get("weather") or []
    if isinstance(w, list) and w:
        code = w[0].get("id")

    return (
        temp_c if temp_c is not None else np.nan,
        float(precip_mm) if not math.isnan(float(precip_mm)) else 0.0,
        wind_mps if wind_mps is not None else np.nan,
        code if code is not None else np.nan,
    )

def clean_openweather_current(lat: float, lon: float) -> pd.DataFrame:
    data = _ow_now(lat, lon)
    if not data:
        return _empty()

    ts = pd.to_datetime(int(data.get("dt", 0)), unit="s", utc=True)
    temp_c, precip_mm, wind_mps, code = _extract_weather_fields(data)

    df = pd.DataFrame([{
        "timestamp_utc": ts,
        "agency": "OPENWEATHER",
        "mode": "weather",
        "route_id": np.nan,
        "station_id": f"{lat:.4f},{lon:.4f}",
        "direction": np.nan,
        "origin": np.nan,
        "destination": np.nan,
        "travel_time_min": np.nan,
        "delay_min": np.nan,
        "headway_min": np.nan,
        "distance_km": np.nan,
        "congestion_idx": np.nan,
        "temp_c": temp_c,
        "precip_mm": precip_mm,
        "wind_mps": wind_mps,
        "weather_code": code,
    }])

    df["timestamp_utc"] = to_utc_15min(df["timestamp_utc"])
    df = ensure_all_columns(df).dropna(subset=["timestamp_utc"]).drop_duplicates()
    df = coerce_dtypes(df)
    return df.reset_index(drop=True)

def clean_openweather_hourly(lat: float, lon: float, hours: int = 12) -> pd.DataFrame:
    data = _ow_hourly(lat, lon)
    if not data:
        return _empty()

    hourly = data.get("hourly") or []
    if not hourly:
        return _empty()

    rows = []
    for h in hourly[:hours]:
        ts = pd.to_datetime(int(h.get("dt", 0)), unit="s", utc=True)
        temp_c, precip_mm, wind_mps, code = _extract_weather_fields(h)
        rows.append({
            "timestamp_utc": ts,
            "agency": "OPENWEATHER",
            "mode": "weather",
            "route_id": np.nan,
            "station_id": f"{lat:.4f},{lon:.4f}",
            "direction": np.nan,
            "origin": np.nan,
            "destination": np.nan,
            "travel_time_min": np.nan,
            "delay_min": np.nan,
            "headway_min": np.nan,
            "distance_km": np.nan,
            "congestion_idx": np.nan,
            "temp_c": temp_c,
            "precip_mm": precip_mm,
            "wind_mps": wind_mps,
            "weather_code": code,
        })

    df = pd.DataFrame(rows)
    df["timestamp_utc"] = to_utc_15min(df["timestamp_utc"])
    df = ensure_all_columns(df).dropna(subset=["timestamp_utc"]).drop_duplicates()
    return df.sort_values("timestamp_utc").reset_index(drop=True)
