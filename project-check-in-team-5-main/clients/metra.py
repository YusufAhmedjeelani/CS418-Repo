# clients/metra.py
from __future__ import annotations
import os, json
from typing import Dict, Any, Optional, List
from datetime import datetime
from dotenv import load_dotenv
load_dotenv()

STATION_INBOUND_PATH = os.getenv("METRA_STATION_INBOUND_JSON", "./metra_station_inbound_weekday.json")

class MetraError(Exception):
    pass

def _load_json(path: str) -> Dict[str, Any]:
    if not os.path.exists(path):
        raise MetraError(f"Schedule file not found: {path}")
    with open(path, "r") as f:
        return json.load(f)

def _to_minutes_hhmm(t: str) -> int:
    h, m = t.split(":")
    return int(h) * 60 + int(m)

def next_inbound_from_station(
    origin_stop_id: str,
    *,
    line: Optional[str] = None,
    now_local: Optional[datetime] = None,
    limit: int = 3
) -> Dict[str, Any]:

    data = _load_json(STATION_INBOUND_PATH)
    now_local = now_local or datetime.now()
    now_min = now_local.hour * 60 + now_local.minute
    aliases = data.get("aliases", {})
    stations = data.get("stations", {})
    deps_by_station = data.get("departures_by_station", {})
    lines_by_station = data.get("lines_by_station", {})

    canonical = origin_stop_id
    up = origin_stop_id.strip().upper()
    if up in aliases:
        canonical = aliases[up][0]
    elif up in stations:
        canonical = up  
    departures = deps_by_station.get(canonical, [])
    if not departures:
        return {"mode": "Metra", "message": f"No inbound schedule for {origin_stop_id}", "arrivals": []}

    if line:
        departures = [d for d in departures if d.get("line") == line]

    cand = []
    for d in departures:
        dep = d.get("time")
        if not dep: 
            continue
        dep_min = _to_minutes_hhmm(dep)
        if dep_min >= now_min:
            cand.append({
                "trip_id": d.get("trip_id"),
                "line": d.get("line"),
                "origin_stop_id": canonical,
                "departure_local": dep,
                "terminal_stop_id": d.get("to_terminal"),
                "terminal_name": d.get("to_terminal_name"),
                "arrival_local": d.get("arrive_terminal"),
                "eta_minutes": dep_min - now_min,  
                "in_vehicle_minutes": _to_minutes_hhmm(d.get("arrive_terminal")) - dep_min
            })

    if not cand:
        return {"mode": "Metra", "message": "No more inbound trains today", "arrivals": []}

    cand.sort(key=lambda x: x["eta_minutes"])
    return {
        "mode": "Metra",
        "origin": canonical,
        "dest": cand[0]["terminal_stop_id"],
        "next": cand[0],
        "arrivals": cand[:limit]
    }