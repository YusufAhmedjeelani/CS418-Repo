from flask import Flask, jsonify, render_template
from clients.cta import get_station_arrivals
from clients.tomtom import get_drive_eta
from clients.weather import get_current_and_hourly
from clients.clean_metra import clean_metra_from_function
from processing import list_regions, list_places, process_place
from clients.mapbox import MAPBOX_TOKEN
import os
import json

import math

def clean_json(data):
    if isinstance(data, list):
        return [clean_json(item) for item in data]
    if isinstance(data, dict):
        return {k: clean_json(v) for k, v in data.items()}
    if isinstance(data, float) and (math.isnan(data) or math.isinf(data)):
        return None
    return data

# Flask web application that serves transit, driving, weather, and Metra API data.
app = Flask(__name__)

@app.route('/')
def home():
    return render_template('index.html', mapbox_token=MAPBOX_TOKEN)

@app.route('/api/cta')
def api_cta():
    try:
        cta = get_station_arrivals(mapid=40380, route="Blue", max_results=5)
        return jsonify(cta)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/drive')
def api_drive():
    try:
        drive = get_drive_eta(
            origin_lat=41.8881, origin_lon=-87.6298,
            dest_lat=41.8708, dest_lon=-87.6505
        )
        return jsonify(drive)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/weather')
def api_weather():
    try:
        weather = get_current_and_hourly(lat=41.8708, lon=-87.6505, units="imperial")
        return jsonify(weather)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/metra')
def api_metra():
    try:
        df = clean_metra_from_function(origin_stop_id="HOMEWOOD", line="ME", limit=3)
        data = df[['station_id', 'station_name', 'lat', 'lon',
                   'departure_local', 'travel_time_min', 'route_id',
                   'timestamp_utc']].to_dict(orient='records')
        return jsonify({"arrivals": data})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/cities')
def api_cities():
    folder = "locations"  # Your folder with CITY_W.JSON, CITY_N.JSON etc.
    all_cities = []

    for file in os.listdir(folder):
        if file.endswith(".JSON"):
            path = os.path.join(folder, file)
            with open(path, "r") as f:
                data = json.load(f)

                for region, cities in data.items():
                    region_clean = region.replace("_", " ")
                    for city_name, info in cities.items():
                        if "drive" in info:
                            lat = info["drive"]["origin_lat"]
                            lon = info["drive"]["origin_lon"]

                            all_cities.append({
                                "city": city_name,
                                "region": region_clean,
                                "lat": lat,
                                "lon": lon,
                                "metra": info.get("metra", []),
                                "cta": info.get("cta", [])
                            })


    return jsonify(all_cities)

@app.route('/api/commute_summary/<region>/<place>')
def api_commute_summary(region, place):
    try:
        weather, options, df_scored = process_place(region, place, k_top=5)

        return jsonify({
            "weather": clean_json(weather),
            "options": clean_json(options),
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
@app.route('/api/list_regions')
def api_regions():
    return jsonify(list_regions())

@app.route('/api/list_places/<region>')
def api_places(region):
    return jsonify(list_places(region))

if __name__ == '__main__':
    app.run(debug=True)
