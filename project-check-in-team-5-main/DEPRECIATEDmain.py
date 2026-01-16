
import os
import time
from dotenv import load_dotenv

load_dotenv()

from clients.cta import get_station_arrivals
from clients.tomtom import get_drive_eta
from clients.weather import get_current_and_hourly
from clients.metra import next_inbound_from_station


def demo():
    print("=== CTA demo (Clark/Lake, Blue Line) ===")
    try:

        cta = get_station_arrivals(mapid=40380, route="Blue", max_results=5) # 
        for a in cta["arrivals"][:3]:
            print(f"- {a['route']} to {a['destination']} at {a['predicted_arrival_str']} (delayed={a['delayed']})")
    except Exception as e:
        print("CTA error:", e)

    print("\n=== TomTom demo (Home -> UIC) ===")
    try:
        drive = get_drive_eta(origin_lat=41.8881, origin_lon=-87.6298, dest_lat=41.8708, dest_lon=-87.6505) #Generally for ARC
        print(f"- ETA ~ {drive['eta_minutes']} min, distance {drive['distance_km']} km; why={drive['why']}")
    except Exception as e:
        print("TomTom error:", e)

    print("\n=== OpenWeather demo (UIC coords) ===")
    try:
        weather = get_current_and_hourly(lat=41.8708, lon=-87.6505, units="imperial")
        cur = weather["current"]
        print(f"- Now: {cur['temp']}°, wind {cur['wind_speed']} mph, {cur['weather']}")
        print("- Next hours:")
        for h in weather["hourly"]:
            print(f"  • ts={h['ts']}, temp={h['temp']}, pop={h['pop']}, {h['weather']}")
    except Exception as e:
        print("Weather error:", e)

    print("\n=== Metra demo (inbound to downtown) ===")
    try:
        from clients.metra import next_inbound_from_station
        m = next_inbound_from_station(origin_stop_id="HOMEWOOD", line="ME", limit=3)
        print(f"- Next: {m.get('next')}")
        for a in m.get("arrivals", []):
            print(f"  • dep {a['departure_local']} -> {a['terminal_name']} at {a['arrival_local']} "
                f"(line={a['line']}, in_vehicle={a['in_vehicle_minutes']}m)")
    except Exception as e:
        print("Metra error:", e)


if __name__ == "__main__":
    demo()
