import numpy as np
import pandas as pd

from clients.clean_schema import REQUIRED_COLS, ensure_all_columns, to_utc_15min, coerce_dtypes

try:
    from clients.tomtom import get_drive_eta
except Exception:
    get_drive_eta = None

def _empty() -> pd.DataFrame:
    return ensure_all_columns(pd.DataFrame(columns=REQUIRED_COLS))

def _fmt_point(lat: float, lon: float) -> str:
    return f"{float(lat):.5f},{float(lon):.5f}"

def clean_tomtom_from_function(origin_lat: float, origin_lon: float, dest_lat: float, dest_lon: float) -> pd.DataFrame:
    if get_drive_eta is None:
        return _empty()

    try:
        info = get_drive_eta(origin_lat, origin_lon, dest_lat, dest_lon)
    except Exception:
        return _empty()

    travel_time_min = info.get("eta_minutes", np.nan)
    distance_km     = info.get("distance_km", np.nan)

    #TODO
    now_utc = pd.Timestamp.now(tz="UTC")

    row = {
        "timestamp_utc": now_utc,
        "agency": "TOMTOM",
        "mode": "road",
        "route_id": np.nan,
        "station_id": f"{_fmt_point(origin_lat, origin_lon)}->{_fmt_point(dest_lat, dest_lon)}",
        "direction": np.nan,
        "origin": _fmt_point(origin_lat, origin_lon),
        "destination": _fmt_point(dest_lat, dest_lon),
        "travel_time_min": travel_time_min,
        "delay_min": np.nan,
        "headway_min": np.nan,
        "distance_km": distance_km,
        "congestion_idx": np.nan,
        "temp_c": np.nan,
        "precip_mm": np.nan,
        "wind_mps": np.nan,
        "weather_code": np.nan,
    }

    df = pd.DataFrame([row])
    df["timestamp_utc"] = to_utc_15min(df["timestamp_utc"])
    df = ensure_all_columns(df).dropna(subset=["timestamp_utc"]).drop_duplicates()
    df = coerce_dtypes(df)
    return df.reset_index(drop=True)
