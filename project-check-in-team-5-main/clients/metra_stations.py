import pandas as pd

def load_all_metra_stations():
    stops_df = pd.read_csv("clients/metra_gtfs/stops.txt")
    stops_df.columns = stops_df.columns.str.strip().str.lower()
    return stops_df[['stop_id', 'stop_name', 'stop_lat', 'stop_lon',
                 'zone_id', 'stop_url', 'wheelchair_boarding']]
