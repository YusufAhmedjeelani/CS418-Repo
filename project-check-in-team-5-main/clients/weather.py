"""
OpenWeather client using FREE endpoints:
- Current:   /data/2.5/weather
- Forecast:  /data/2.5/forecast  (3-hour steps)

Returns the same structure: {"current": {...}, "hourly": [...], "data_age_seconds": ...}
"""

from __future__ import annotations
import os, time
from typing import Dict, Any, List
import requests
from dotenv import load_dotenv

load_dotenv()
OWM_KEY = os.getenv("OPENWEATHER_API_KEY")

class WeatherError(Exception):
    pass

def get_current_and_hourly(lat: float, lon: float, units: str = "imperial") -> Dict[str, Any]:
    """
    Uses FREE endpoints to avoid One Call access issues.
    - current from /weather
    - next ~6 hours (2 x 3h blocks) from /forecast
    """
    if not OWM_KEY:
        raise WeatherError("OPENWEATHER_API_KEY not set")

    t0 = time.time()

    cur_url = "https://api.openweathermap.org/data/2.5/weather"
    cur_params = {"lat": lat, "lon": lon, "units": units, "appid": OWM_KEY}
    cur_resp = requests.get(cur_url, params=cur_params, timeout=15)
    cur_resp.raise_for_status()
    cur = cur_resp.json()

    current = {
        "temp": (cur.get("main") or {}).get("temp"),
        "wind_speed": (cur.get("wind") or {}).get("speed"),
        "weather": ((cur.get("weather") or [{}])[0]).get("description"),
    }

    fc_url = "https://api.openweathermap.org/data/2.5/forecast"
    fc_params = {"lat": lat, "lon": lon, "units": units, "appid": OWM_KEY, "cnt": 3}
    fc_resp = requests.get(fc_url, params=fc_params, timeout=15)
    fc_resp.raise_for_status()
    fc = fc_resp.json()

    hourly: List[Dict[str, Any]] = []
    for item in (fc.get("list") or [])[:3]:  
        hourly.append({
            "ts": item.get("dt"),
            "temp": (item.get("main") or {}).get("temp"),
            "pop": item.get("pop"),
            "weather": ((item.get("weather") or [{}])[0]).get("description"),
        })

    age = time.time() - t0
    return {
        "current": current,
        "hourly": hourly,
        "data_age_seconds": round(age, 2),
        "raw": {"weather": cur, "forecast": fc}
    }
