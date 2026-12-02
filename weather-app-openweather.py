import os
import time

import requests

try:
    from dotenv import load_dotenv
    load_dotenv()  # reads OPENWEATHER_KEY from a .env file
except ImportError:
    pass  # python-dotenv not installed, the key can be typed in instead

BASE_URL = "https://api.openweathermap.org/data/2.5"
CACHE_SECONDS = 300  # reuse results for 5 minutes (saves API requests)
cache = {}


def get_api_key():
    """Read the key from .env, or ask for it. It is never stored in the code."""
    key = os.getenv("OPENWEATHER_KEY")
    if not key:
        key = input("Enter your OpenWeather API key: ").strip()
    return key


def call_api(endpoint, city, key):
    """Call the API and return the JSON, or None with a clear message."""
    cache_key = (endpoint, city.lower())
    saved = cache.get(cache_key)
    if saved and time.time() - saved[0] < CACHE_SECONDS:
        return saved[1]

    params = {"q": city, "appid": key, "units": "metric"}
    try:
        response = requests.get(f"{BASE_URL}/{endpoint}",
                                params=params, timeout=10)
    except requests.exceptions.RequestException:
        print("Network problem. Check your internet connection.")
        return None

    if response.status_code == 404:
        print("City not found. Check the spelling.")
        return None
    if response.status_code == 401:
        print("Invalid API key. A new key can take a couple of hours to work.")
        return None
    if response.status_code != 200:
        print("API error:", response.status_code)
        return None

    try:
        data = response.json()
    except ValueError:
        print("Unexpected reply from the server.")
        return None

    cache[cache_key] = (time.time(), data)
    return data


def show_current(data):
    """Print current weather. .get() keeps missing fields from crashing."""
    main = data.get("main", {})
    weather = (data.get("weather") or [{}])[0]
    wind = data.get("wind", {})

    print(f"\nWeather in {data.get('name', 'unknown city')}:")
    print("Temperature:", main.get("temp", "n/a"), "°C")
    print("Humidity:", main.get("humidity", "n/a"), "%")
    print("Condition:", weather.get("description", "n/a"))
    print("Wind speed:", wind.get("speed", "n/a"), "m/s")


def show_forecast(data):
    """Pick one entry per day (around 12:00) and print a small table."""
    days = {}
    for item in data.get("list", []):
        text = item.get("dt_txt", "")
        date = text[:10]
        if date not in days or "12:00:00" in text:
            days[date] = item

    print("\n5-day forecast:")
    print(f"{'Date':<12}{'Temp (°C)':>10}  Description")
    print("-" * 40)
    for date in list(days)[:5]:
        item = days[date]
        temp = item.get("main", {}).get("temp", "n/a")
        desc = (item.get("weather") or [{}])[0].get("description", "n/a")
        print(f"{date:<12}{temp:>10}  {desc}")


def main():
    key = get_api_key()
    if not key:
        print("An API key is required.")
        return

    while True:
        city = input("\nCity (blank to quit): ").strip()
        if not city:
            print("Goodbye!")
            break

        current = call_api("weather", city, key)
        if current is None:
            continue
        show_current(current)

        forecast = call_api("forecast", city, key)
        if forecast:
            show_forecast(forecast)


if __name__ == "__main__":
    main()
