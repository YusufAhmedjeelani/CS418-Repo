import numpy as np
import pandas as pd
import pytz

from clients.clean_schema import REQUIRED_COLS, ensure_all_columns, to_utc_15min, coerce_dtypes
from clients.cta import get_station_arrivals, CTAError

CHI_TZ = pytz.timezone("America/Chicago")

# --- New: CTA route label normalization ----
CTA_ROUTE_LABELS = {
    "Red": "Red",
    "Blue": "Blue",
    "G": "Green",       # CTA uses "G"
    "Green": "Green",
    "Brn": "Brown",     # CTA uses "Brn"
    "Brown": "Brown",
    "Org": "Orange",    # CTA uses "Org"
    "Orange": "Orange",
    "P": "Purple",      # CTA uses "P"
    "Purple": "Purple",
    "Pink": "Pink",
    "Y": "Yellow",      # CTA uses "Y"
    "Yellow": "Yellow",
}

def _normalize_cta_route_id(route):
    """Map CTA internal route codes to nice display names."""
    if pd.isna(route):
        return route
    rid = str(route)
    return CTA_ROUTE_LABELS.get(rid, rid)


def _parse_cta_time_to_utc(series: pd.Series) -> pd.Series:
    ts_local = pd.to_datetime(series, errors="coerce")

    if ts_local.dt.tz is None:
        ts_local = ts_local.dt.tz_localize(CHI_TZ, nonexistent="NaT", ambiguous="NaT")
    else:
        ts_local = ts_local.dt.tz_convert(CHI_TZ)

    return ts_local.dt.tz_convert("UTC")


def clean_cta_from_function(mapid: int, route: str | None = None, max_results: int = 8) -> pd.DataFrame:
    try:
        res = get_station_arrivals(mapid=mapid, route=route, max_results=max_results)
    except CTAError:
        return ensure_all_columns(pd.DataFrame(columns=REQUIRED_COLS))

    arrivals = res.get("arrivals") or []
    if not arrivals:
        return ensure_all_columns(pd.DataFrame(columns=REQUIRED_COLS))

    df = pd.DataFrame(arrivals)

    df["agency"]      = "CTA"
    df["mode"]        = "rail"
    df["route_id"]    = df.get("route", np.nan)
    df["station_id"]  = str(mapid)
    df["origin"]      = df.get("station_name", str(mapid))
    df["destination"] = df.get("destination", np.nan)

    # --- New: normalize CTA route IDs here ---
    df["route_id"] = df["route_id"].apply(_normalize_cta_route_id)

    if "direction" not in df.columns:
        df["direction"] = np.nan

    if "predicted_arrival_str" in df.columns:
        df["timestamp_utc"] = _parse_cta_time_to_utc(df["predicted_arrival_str"])
    else:
        df["timestamp_utc"] = pd.NaT

    now_utc = pd.Timestamp.now(tz="UTC")
    eta_min = (pd.to_datetime(df["timestamp_utc"]) - now_utc) / pd.Timedelta(minutes=1)
    df["travel_time_min"] = pd.to_numeric(eta_min, errors="coerce").clip(lower=0)

    df["delay_min"]   = np.nan
    df["headway_min"] = np.nan

    for col in ["distance_km", "congestion_idx", "temp_c", "precip_mm", "wind_mps", "weather_code"]:
        if col not in df.columns:
            df[col] = np.nan

    df["timestamp_utc"] = to_utc_15min(df["timestamp_utc"])
    df = ensure_all_columns(df)
    df = coerce_dtypes(df)
    df = df.dropna(subset=["timestamp_utc"]).drop_duplicates()

    return df.sort_values("timestamp_utc").reset_index(drop=True)
