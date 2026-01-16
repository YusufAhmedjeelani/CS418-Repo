import numpy as np
import pandas as pd

# unified schema every cleaned table must follow
REQUIRED_COLS = [
    "timestamp_utc","agency","mode","route_id","station_id","direction",
    "origin","destination","travel_time_min","delay_min","headway_min",
    "distance_km","congestion_idx","temp_c","precip_mm","wind_mps","weather_code"
]

def ensure_all_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Add any missing REQUIRED_COLS as NaN and return columns in standard order."""
    for c in REQUIRED_COLS:
        if c not in df.columns:
            df[c] = np.nan
    return df[REQUIRED_COLS].copy()

def to_utc_15min(series) -> pd.Series:
    """Convert timestamps to timezone-aware UTC and floor to 15-minute bins."""
    dt = pd.to_datetime(series, errors="coerce", utc=True)
    return dt.dt.floor("15min")

DTYPES = {
    "timestamp_utc": "datetime64[ns, UTC]",
    "agency": "string",
    "mode": "string",
    "route_id": "string",
    "station_id": "string",
    "direction": "string",
    "origin": "string",
    "destination": "string",
    "travel_time_min": "float64",
    "delay_min": "float64",
    "headway_min": "float64",
    "distance_km": "float64",
    "congestion_idx": "float64",
    "temp_c": "float64",
    "precip_mm": "float64",
    "wind_mps": "float64",
    "weather_code": "float64",
}

def coerce_dtypes(df: pd.DataFrame) -> pd.DataFrame:
    for c, t in DTYPES.items():
        if c not in df.columns:
            continue
        if c == "timestamp_utc":
            df[c] = pd.to_datetime(df[c], utc=True, errors="coerce")
        elif t == "string":
            df[c] = df[c].astype("string")
        else:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df
