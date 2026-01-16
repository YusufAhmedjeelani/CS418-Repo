\
"""
TomTom Routing API client for traffic-aware driving ETA.
Docs: https://developer.tomtom.com/routing-api/documentation
We call calculateRoute with traffic=true to get current travel time.
"""

from __future__ import annotations
import os
import time
from typing import Dict, Any
import requests
from dotenv import load_dotenv

load_dotenv()

TOMTOM_KEY = os.getenv("TOMTOM_API_KEY")


class TomTomError(Exception):
    pass


def get_drive_eta(origin_lat: float, origin_lon: float, dest_lat: float, dest_lon: float) -> Dict[str, Any]:
    """
    Returns travel time (with traffic) and distance between origin and destination.
    """
    if not TOMTOM_KEY:
        raise TomTomError("TOMTOM_API_KEY not set")

    path = f"https://api.tomtom.com/routing/1/calculateRoute/{origin_lat},{origin_lon}:{dest_lat},{dest_lon}/json"
    params = {
        "key": TOMTOM_KEY,
        "traffic": "true",
        "computeTravelTimeFor": "all"  
    }
    t0 = time.time()
    resp = requests.get(path, params=params, timeout=15)
    age = time.time() - t0
    resp.raise_for_status()
    data = resp.json()

    summary = (data.get("routes") or [{}])[0].get("summary", {})
    travel_time_seconds = summary.get("travelTimeInSeconds")
    no_traffic_time_seconds = summary.get("noTrafficTravelTimeInSeconds")
    length_in_meters = summary.get("lengthInMeters")

    why = []
    if travel_time_seconds and no_traffic_time_seconds:
        delta = travel_time_seconds - no_traffic_time_seconds
        if delta > 0:
            why.append(f"Traffic adds ~{round(delta/60)} min")

    return {
        "mode": "Drive",
        "eta_minutes": None if travel_time_seconds is None else round(travel_time_seconds / 60),
        "distance_km": None if length_in_meters is None else round(length_in_meters / 1000, 2),
        "why": why or ["Traffic-aware via TomTom"],
        "data_age_seconds": round(age, 2),
        "raw": data
    }
