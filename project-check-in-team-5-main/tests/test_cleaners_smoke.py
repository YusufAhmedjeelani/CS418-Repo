import pandas as pd
from clients.clean_schema import REQUIRED_COLS
from clients.clean_cta import clean_cta_from_function
from clients.clean_metra import clean_metra_from_function
from clients.clean_tomtom import clean_tomtom_from_function
from clients.clean_weather import clean_openweather_current, clean_openweather_hourly

def _assert_schema(df: pd.DataFrame):
    assert list(df.columns) == REQUIRED_COLS

def test_cta_smoke_no_crash():
    df = clean_cta_from_function(mapid=40380, route=None, max_results=2)
    _assert_schema(df)

def test_metra_smoke_no_crash():
    df = clean_metra_from_function(origin_stop_id="HOMEWOOD", line="ME", limit=2)
    _assert_schema(df)

def test_tomtom_smoke_no_crash():
    df = clean_tomtom_from_function(41.8708, -87.6505, 41.8826, -87.6226)
    _assert_schema(df)

def test_weather_smoke_no_crash():
    lat, lon = 41.8708, -87.6505
    now = clean_openweather_current(lat, lon)
    hr = clean_openweather_hourly(lat, lon, hours=2)
    _assert_schema(now)
    _assert_schema(hr)
