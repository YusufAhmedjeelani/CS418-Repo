import numpy as np
import pandas as pd
import pytz

from clients.clean_schema import REQUIRED_COLS, ensure_all_columns, to_utc_15min, coerce_dtypes
from clients.metra import next_inbound_from_station

tz_chi = pytz.timezone("America/Chicago")

def clean_metra_from_function(origin_stop_id: str, line: str | None = None, limit: int = 5) -> pd.DataFrame:
    res = next_inbound_from_station(origin_stop_id=origin_stop_id, line=line, limit=limit)
    arrivals = res.get("arrivals") or []
    if not arrivals:
        return ensure_all_columns(pd.DataFrame(columns=REQUIRED_COLS))

    df = pd.DataFrame(arrivals)

    # Load station name + lat/lon from GTFS
    stops_df = pd.read_csv("clients/metra_gtfs/stops.txt")
    stops_df.columns = stops_df.columns.str.strip()
    stops_df = stops_df[['stop_id', 'stop_name', 'stop_lat', 'stop_lon']]
    
    # Add station coordinates
    df = df.merge(stops_df, left_on="origin_stop_id", right_on="stop_id", how="left")
    df.rename(columns={"stop_lat": "lat", "stop_lon": "lon", "stop_name": "station_name"}, inplace=True)
    df["station_id"] = df["origin_stop_id"]  # Ensure correct ID

    
    # Standardized fields
    df["agency"]      = "METRA"
    df["mode"]        = "rail"
    df["direction"]   = "inbound"
    df["station_id"]  = str(origin_stop_id)
    df["origin"]      = str(origin_stop_id)
    df["destination"] = df.get("terminal_stop_id", np.nan)
    df["route_id"]    = df.get("line", np.nan)

    # Minutes in vehicle
    df["travel_time_min"] = pd.to_numeric(df.get("in_vehicle_minutes", np.nan), errors="coerce")

    # Not provided
    df["delay_min"]   = np.nan
    df["headway_min"] = np.nan
    for col in ["distance_km","congestion_idx","temp_c","precip_mm","wind_mps","weather_code"]:
        if col not in df.columns:
            df[col] = np.nan

    # UTC timestamps from today's Chicago date + local HH:MM
    now_chi = pd.Timestamp.now(tz=tz_chi)
    today = now_chi.date()

    if "departure_local" in df.columns:
        dep_local = pd.to_datetime([f"{today} {str(t)}" for t in df["departure_local"]], errors="coerce")
        dep_local = dep_local.tz_localize(tz_chi, nonexistent="NaT", ambiguous="NaT").tz_convert("UTC")
        df["timestamp_utc"] = dep_local
    else:
        df["timestamp_utc"] = pd.NaT

    # Snap, enforce schema & dtypes, de-dup, sort
    df["timestamp_utc"] = to_utc_15min(df["timestamp_utc"])
    df = ensure_all_columns(df)
    df = coerce_dtypes(df)
    df = df.dropna(subset=["timestamp_utc"]).drop_duplicates()
    return df.sort_values("timestamp_utc").reset_index(drop=True)
