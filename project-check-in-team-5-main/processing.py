from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Any, Tuple, Optional

import pandas as pd

from clients.clean_cta import clean_cta_from_function
from clients.clean_metra import clean_metra_from_function
from clients.clean_weather import clean_openweather_hourly
from clients.clean_tomtom import clean_tomtom_from_function

#UIC ARC coordinates

UIC_LAT = 41.8708
UIC_LON = -87.6505

_REGION_INDEX: Dict[str, Path] | None = None


def _filter_future_rows(df: pd.DataFrame) -> pd.DataFrame:
    """
    Keep rows whose timestamp_utc is >= current time rounded down
    to the nearest 15-minute bucket.
    """
    if df.empty:
        return df

    now = pd.Timestamp.now(tz="UTC")
    return df[df["timestamp_utc"] >= now.floor("15min")].reset_index(drop=True)


def _build_region_index() -> Dict[str, Path]:
    """
    Scan locations/*.json / *.JSON and map region names to file paths.
    Each JSON file is expected to have top-level keys that are region names.
    """
    index: Dict[str, Path] = {}
    locations_dir = Path("locations")
    if not locations_dir.exists():
        return index

    def add_from_path(path: Path) -> None:
        try:
            with path.open("r") as f:
                data = json.load(f)
        except Exception:
            return
        if isinstance(data, dict):
            for region_name in data.keys():
                index[region_name] = path

    # Match both .JSON and .json
    for p in locations_dir.glob("*.JSON"):
        add_from_path(p)
    for p in locations_dir.glob("*.json"):
        add_from_path(p)

    return index


def get_region_index() -> Dict[str, Path]:
    """Return cached region -> JSON path mapping."""
    global _REGION_INDEX
    if _REGION_INDEX is None:
        _REGION_INDEX = _build_region_index()
    return _REGION_INDEX


def list_regions() -> List[str]:
    """Return all region names discovered from JSON files."""
    return sorted(get_region_index().keys())


def list_places(region: str) -> List[str]:
    """Return all place names for a given region."""
    index = get_region_index()
    if region not in index:
        raise KeyError(f"Region '{region}' not found")

    path = index[region]
    with path.open("r") as f:
        data = json.load(f)

    if region not in data:
        raise KeyError(f"Region '{region}' not found as top-level key in {path}")

    region_dict = data[region]
    if not isinstance(region_dict, dict):
        raise ValueError(f"Region '{region}' in {path} is not a dict")

    return sorted(region_dict.keys())


def _load_place_config(region: str, place: str) -> Dict[str, Any]:
    """Internal helper to load the config dict for a given (region, place)."""
    index = get_region_index()
    if region not in index:
        raise KeyError(f"Region '{region}' not found")

    path = index[region]
    with path.open("r") as f:
        data = json.load(f)

    if region not in data:
        raise KeyError(f"Region '{region}' not found as top-level key in {path}")

    region_dict = data[region]
    if place not in region_dict:
        raise KeyError(f"Place '{place}' not found in region '{region}'")

    return region_dict[place]

def get_clean_snapshot_for_place(region: str, place: str) -> pd.DataFrame:
    """
    For a given region/place:
      - loads config from locations/*.json
      - calls CTA / Metra / TomTom / Weather cleaners
      - concatenates results into a unified dataframe
      - filters to future-ish timestamps

    Fields with empty lists (e.g., metra: [], cta: []) are skipped.
    """
    place_cfg = _load_place_config(region, place)
    dfs: List[pd.DataFrame] = []

    #METRA
    for metra_cfg in place_cfg.get("metra") or []:
        df_m = clean_metra_from_function(
            origin_stop_id=metra_cfg["origin_stop_id"],
            line=metra_cfg["line"],
            limit=5,
        )
        if not df_m.empty:
            dfs.append(df_m)

    #CTA
    for cta_cfg in place_cfg.get("cta") or []:
        df_c = clean_cta_from_function(
            mapid=cta_cfg["mapid"],
            route=None,          
            max_results=8,
        )
        if not df_c.empty:
            dfs.append(df_c)

    #DRIVING/TOMTOM
    drive_cfg = place_cfg.get("drive")
    if drive_cfg:
        df_drive = clean_tomtom_from_function(
            origin_lat=drive_cfg["origin_lat"],
            origin_lon=drive_cfg["origin_lon"],
            dest_lat=UIC_LAT,
            dest_lon=UIC_LON,
        )
        if not df_drive.empty:
            dfs.append(df_drive)

    #WEATHER
    df_wx = clean_openweather_hourly(
        lat=UIC_LAT,
        lon=UIC_LON,
        hours=6,
    )
    if not df_wx.empty:
        dfs.append(df_wx)

    if not dfs:
        return pd.DataFrame()

    df_all = pd.concat(dfs, ignore_index=True)
    return _filter_future_rows(df_all)


DEFAULT_CONFIG: Dict[str, Any] = {
    # CTA
    "cta_mapid": 40380,        
    "cta_route": None,

    # METRA
    "metra_origin": "HOMEWOOD",
    "metra_line": "ME",

    # DRIVING/TOMTOM
    "origin_lat": 41.50,
    "origin_lon": -87.65,
    "dest_lat": UIC_LAT,
    "dest_lon": UIC_LON,

    # WEATHER
    "weather_lat": UIC_LAT,
    "weather_lon": UIC_LON,
}


def get_clean_snapshot(config: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
    if config is None:
        regions = list_regions()
        if not regions:
            raise RuntimeError("No regions found in locations/*.json")

        region = regions[0]
        places = list_places(region)
        if not places:
            raise RuntimeError(f"No places found for region '{region}'")

        return get_clean_snapshot_for_place(region, places[0])
    cta_df = clean_cta_from_function(
        mapid=config["cta_mapid"],
        route=config["cta_route"],
        max_results=8,
    )

    metra_df = clean_metra_from_function(
        origin_stop_id=config["metra_origin"],
        line=config["metra_line"],
        limit=5,
    )

    weather_df = clean_openweather_hourly(
        lat=config["weather_lat"],
        lon=config["weather_lon"],
        hours=6,
    )

    tomtom_df = clean_tomtom_from_function(
        origin_lat=config["origin_lat"],
        origin_lon=config["origin_lon"],
        dest_lat=config["dest_lat"],
        dest_lon=config["dest_lon"],
    )

    df_all = pd.concat(
        [cta_df, metra_df, weather_df, tomtom_df],
        ignore_index=True
    )

    return _filter_future_rows(df_all)

def attach_weather(df_all: pd.DataFrame) -> pd.DataFrame:

    wx = df_all[df_all["mode"] == "weather"][[
        "timestamp_utc", "temp_c", "precip_mm", "wind_mps", "weather_code"
    ]].drop_duplicates()

    base = df_all[df_all["mode"] != "weather"].copy()

    if wx.empty or base.empty:
        return base

    merged = base.merge(
        wx,
        on="timestamp_utc",
        how="left",
        suffixes=("", "_wx"),
    )

    for col in ["temp_c", "precip_mm", "wind_mps", "weather_code"]:
        wx_col = col + "_wx"
        if wx_col in merged.columns:
            merged[col] = merged[col].where(~merged[col].isna(), merged[wx_col])
            merged.drop(columns=[wx_col], inplace=True)

    return merged


def compute_scores(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    travel = df["travel_time_min"].fillna(9999)
    precip = df.get("precip_mm", 0.0).fillna(0.0)
    wind   = df.get("wind_mps", 0.0).fillna(0.0)
    delay  = df.get("delay_min", 0.0).fillna(0.0)

    ALPHA = 1.0   # per mm precipitation
    BETA  = 0.5   # per m/s wind
    GAMMA = 1.0   # per minute delay

    df["effective_time_min"] = ( travel + ALPHA * precip + BETA  * wind +GAMMA * delay)

    return df


# Weather + option summaries
def summarize_weather(df_all: pd.DataFrame) -> Optional[Dict[str, Any]]:
    wx = df_all[df_all["mode"] == "weather"].copy()
    if wx.empty:
        return None

    now = pd.Timestamp.now(tz="UTC")
    future = wx[wx["timestamp_utc"] >= now]

    if future.empty:
        row = wx.sort_values("timestamp_utc").iloc[0]
    else:
        row = future.sort_values("timestamp_utc").iloc[0]

    return {
        "timestamp_utc": row["timestamp_utc"].isoformat(),
        "temp_c": float(row["temp_c"]),
        "precip_mm": float(row["precip_mm"]),
        "wind_mps": float(row["wind_mps"]),
        "weather_code": int(row["weather_code"]),
    }


def get_top_options(df_scored: pd.DataFrame, k: int = 5) -> List[Dict[str, Any]]:
    commute = df_scored[df_scored["mode"] != "weather"].copy()
    if commute.empty:
        return []
    commute["agency_norm"] = commute["agency"].astype(str).str.upper()
    metra_df = commute[commute["agency_norm"] == "METRA"]
    cta_df   = commute[commute["agency_norm"] == "CTA"]
    road_df  = commute[
        (commute["agency_norm"] == "TOMTOM") | (commute["mode"] == "road")
    ]

    # Pick top N
    top_metra = metra_df.nsmallest(2, "effective_time_min")
    top_cta   = cta_df.nsmallest(2, "effective_time_min")
    top_road  = road_df.nsmallest(1, "effective_time_min")

    selected_frames = [top_metra, top_cta, top_road]
    selected_frames = [df for df in selected_frames if not df.empty]

    if not selected_frames:
        combined = commute.nsmallest(k, "effective_time_min")
    else:
        combined = pd.concat(selected_frames, ignore_index=False)

        combined = combined.drop_duplicates(
            subset=[
                "agency", "mode", "route_id",
                "timestamp_utc", "origin", "destination", "travel_time_min"
            ]
        )

        combined = combined.sort_values("effective_time_min").head(k)

    options: List[Dict[str, Any]] = []
    for _, r in combined.iterrows():
        options.append({
            "timestamp_utc": r["timestamp_utc"].isoformat(),
            "mode": str(r["mode"]),
            "agency": str(r["agency"]),
            "route_id": str(r["route_id"]),
            "origin": str(r["origin"]),
            "destination": str(r["destination"]),
            "travel_time_min": float(r["travel_time_min"]),
            "effective_time_min": float(r["effective_time_min"]),
            "temp_c": float(r.get("temp_c", float("nan"))),
            "precip_mm": float(r.get("precip_mm", float("nan"))),
            "wind_mps": float(r.get("wind_mps", float("nan"))),
        })

    return options


def summarize_modes(df_scored: pd.DataFrame) -> Dict[str, Any]:
    summary: Dict[str, Any] = {}

    for mode in ["rail", "road"]:
        mode_rows = df_scored[df_scored["mode"] == mode]
        if mode_rows.empty:
            continue
        best_idx = mode_rows["effective_time_min"].idxmin()
        best = mode_rows.loc[best_idx]

        summary[mode] = {
            "timestamp_utc": best["timestamp_utc"].isoformat(),
            "agency": str(best["agency"]),
            "route_id": str(best["route_id"]),
            "origin": str(best["origin"]),
            "destination": str(best["destination"]),
            "travel_time_min": float(best["travel_time_min"]),
            "effective_time_min": float(best["effective_time_min"]),
            "temp_c": float(best.get("temp_c", float("nan"))),
            "precip_mm": float(best.get("precip_mm", float("nan"))),
            "wind_mps": float(best.get("wind_mps", float("nan"))),
        }

    non_wx = df_scored[df_scored["mode"] != "weather"]
    if not non_wx.empty:
        best_idx = non_wx["effective_time_min"].idxmin()
        best = non_wx.loc[best_idx]

        summary["best_overall"] = {
            "mode": str(best["mode"]),
            "agency": str(best["agency"]),
            "timestamp_utc": best["timestamp_utc"].isoformat(),
            "route_id": str(best["route_id"]),
            "origin": str(best["origin"]),
            "destination": str(best["destination"]),
            "travel_time_min": float(best["travel_time_min"]),
            "effective_time_min": float(best["effective_time_min"]),
            "temp_c": float(best.get("temp_c", float("nan"))),
            "precip_mm": float(best.get("precip_mm", float("nan"))),
            "wind_mps": float(best.get("wind_mps", float("nan"))),
        }

    return summary

def process_place(
    region: str,
    place: str,
    k_top: int = 5
) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]], pd.DataFrame]:
    """
    End-to-end:
      - fetch data for (region, place)
      - attach weather to non-weather rows
      - compute scores
      - return (weather_summary, top_k_options, df_scored)
    """
    df_all = get_clean_snapshot_for_place(region, place)
    if df_all.empty:
        return None, [], df_all

    weather_summary = summarize_weather(df_all)
    df_with_weather = attach_weather(df_all)
    df_scored = compute_scores(df_with_weather)
    top_options = get_top_options(df_scored, k=k_top)

    return weather_summary, top_options, df_scored


def run_snapshot(config: Optional[Dict[str, Any]] = None) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    df_all = get_clean_snapshot(config=config)
    df_wx = attach_weather(df_all)
    df_scored = compute_scores(df_wx)
    summary = summarize_modes(df_scored)
    return df_scored, summary


if __name__ == "__main__":
    regs = list_regions()
    print("Regions:", regs)
    if regs:
        r0 = regs[0]
        places = list_places(r0)
        print(f"Places in {r0}:", places)
        if places:
            w_sum, options, df = process_place(r0, places[0])
            print("\nWeather summary:\n", w_sum)
            print("\nTop options:\n", options)
            print("\nSample scored rows:\n", df.head())
