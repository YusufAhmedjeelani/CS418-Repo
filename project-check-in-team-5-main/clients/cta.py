\
"""
CTA Train Tracker client (station arrivals).
Docs: https://www.transitchicago.com/developers/ttdocs/#ttarrivals
This module polls train ETAs and normalizes the results.
"""

from __future__ import annotations
import os
import time
from typing import List, Dict, Any, Optional
import requests
import xml.etree.ElementTree as ET
from dotenv import load_dotenv

load_dotenv()

CTA_KEY = os.getenv("CTA_TRAIN_TRACKER_KEY")
BASE_URL = "http://lapi.transitchicago.com/api/1.0/ttarrivals.aspx"


class CTAError(Exception):
    pass


def _parse_eta_xml(xml_text: str) -> Dict[str, Any]:
    root = ET.fromstring(xml_text)
    ctatt = {}

    tmst_elem = root.find("tmst")
    if tmst_elem is not None:
        ctatt["timestamp"] = tmst_elem.text

    etas: List[Dict[str, Any]] = []
    for eta in root.findall("eta"):
        item = {}
        for child in list(eta):
            item[child.tag] = child.text if child.text is not None else ""
        etas.append(item)

    ctatt["etas"] = etas
    return ctatt


def get_station_arrivals(mapid: int, route: Optional[str] = None, max_results: int = 5) -> Dict[str, Any]:
    if not CTA_KEY:
        raise CTAError("CTA_TRAIN_TRACKER_KEY not set")

    params = {
        "key": CTA_KEY,
        "mapid": mapid,
        "max": max_results
    }
    if route:
        params["rt"] = route

    t0 = time.time()
    resp = requests.get(BASE_URL, params=params, timeout=15)
    age = time.time() - t0
    resp.raise_for_status()

    parsed = _parse_eta_xml(resp.text)
    now_ts = int(time.time())

    # Normalize outputs
    arrivals = []
    for e in parsed.get("etas", []):
        try:
            prdt = e.get("prdt")  # prediction generated time
            arrT = e.get("arrT")  # predicted arrival time
            staNm = e.get("staNm")
            rt = e.get("rt")
            destNm = e.get("destNm")
            isDly = e.get("isDly") == "1"

            arrivals.append({
                "mode": "CTA",
                "station_name": staNm,
                "route": rt,
                "destination": destNm,
                "predicted_arrival_str": arrT,
                "delayed": isDly,
                "why": [f"{rt} to {destNm}"],
                "data_age_seconds": round(age, 2),
                "raw": e
            })
        except Exception:
            continue

    return {
        "polled_at": now_ts,
        "station_mapid": mapid,
        "route_filter": route,
        "arrivals": arrivals,
        "data_age_seconds": round(age, 2)
    }
