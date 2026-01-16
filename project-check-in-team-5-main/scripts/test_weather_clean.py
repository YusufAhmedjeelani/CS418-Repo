from clients.clean_weather import clean_openweather_current, clean_openweather_hourly
import os

print("Key present?", "yes" if os.getenv("OPENWEATHER_API_KEY") else "no")

lat, lon = 41.8708, -87.6505

print("\n=== OpenWeather CURRENT ===")
now = clean_openweather_current(lat, lon)
print("rows:", len(now))
print(now.head().to_string(index=False))

print("\n=== OpenWeather HOURLY (6) ===")
hour = clean_openweather_hourly(lat, lon, hours=6)
print("rows:", len(hour))
print(hour.head().to_string(index=False))
