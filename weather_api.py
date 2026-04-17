"""
Wetter-API Modul – Open-Meteo (kostenlos, kein API-Key nötig)
Ruft Vorhersagedaten für Koordinaten und Zeitpunkte ab.
https://open-meteo.com/
"""

import requests
import urllib3
from dataclasses import dataclass
from datetime import datetime

# SSL-Warnung unterdrücken (Unternehmensproxy)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


# WMO Weather Code → Beschreibung (deutsch)
WMO_CODES: dict[int, tuple[str, str]] = {
    0: ("Klar", "☀️"),
    1: ("Überwiegend klar", "🌤️"),
    2: ("Teilweise bewölkt", "⛅"),
    3: ("Bewölkt", "☁️"),
    45: ("Nebel", "🌫️"),
    48: ("Reifnebel", "🌫️"),
    51: ("Leichter Nieselregen", "🌦️"),
    53: ("Mäßiger Nieselregen", "🌦️"),
    55: ("Starker Nieselregen", "🌧️"),
    56: ("Gefrierender Nieselregen (leicht)", "🌧️"),
    57: ("Gefrierender Nieselregen (stark)", "🌧️"),
    61: ("Leichter Regen", "🌦️"),
    63: ("Mäßiger Regen", "🌧️"),
    65: ("Starker Regen", "🌧️"),
    66: ("Gefrierender Regen (leicht)", "🌧️"),
    67: ("Gefrierender Regen (stark)", "🌧️"),
    71: ("Leichter Schneefall", "🌨️"),
    73: ("Mäßiger Schneefall", "🌨️"),
    75: ("Starker Schneefall", "❄️"),
    77: ("Schneegriesel", "❄️"),
    80: ("Leichte Regenschauer", "🌦️"),
    81: ("Mäßige Regenschauer", "🌧️"),
    82: ("Heftige Regenschauer", "🌧️"),
    85: ("Leichte Schneeschauer", "🌨️"),
    86: ("Starke Schneeschauer", "❄️"),
    95: ("Gewitter", "⛈️"),
    96: ("Gewitter mit leichtem Hagel", "⛈️"),
    99: ("Gewitter mit starkem Hagel", "⛈️"),
}


@dataclass
class WeatherData:
    lat: float
    lon: float
    timestamp: datetime
    temperature_c: float | None = None
    feels_like_c: float | None = None
    humidity_pct: float | None = None
    wind_speed_kmh: float | None = None
    wind_gust_kmh: float | None = None
    wind_deg: int | None = None
    rain_mm: float | None = None
    snow_mm: float | None = None
    clouds_pct: float | None = None
    pressure_hpa: float | None = None
    description: str = ""
    icon: str = ""

    @property
    def wind_direction_str(self) -> str:
        if self.wind_deg is None:
            return ""
        dirs = ["N", "NNO", "NO", "ONO", "O", "OSO", "SO", "SSO",
                "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
        idx = round(self.wind_deg / 22.5) % 16
        return dirs[idx]


def fetch_forecast_openmeteo(
    lat: float,
    lon: float,
    target_time: datetime,
) -> WeatherData | None:
    """
    Holt die stündliche Vorhersage von Open-Meteo.
    Findet den nächstgelegenen Zeitslot zum target_time.
    """
    date_str = target_time.strftime("%Y-%m-%d")
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": (
            "temperature_2m,apparent_temperature,relative_humidity_2m,"
            "precipitation,snowfall,cloud_cover,surface_pressure,"
            "wind_speed_10m,wind_gusts_10m,wind_direction_10m,weather_code"
        ),
        "start_date": date_str,
        "end_date": date_str,
        "timezone": "auto",
    }
    try:
        resp = requests.get(url, params=params, timeout=15, verify=False)
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException:
        return None

    hourly = data.get("hourly")
    if not hourly or not hourly.get("time"):
        return None

    # Nächsten Stunden-Slot finden
    times = hourly["time"]  # Format: "2026-04-17T08:00"
    best_idx = 0
    best_diff = float("inf")
    for i, t_str in enumerate(times):
        t = datetime.fromisoformat(t_str)
        diff = abs((t - target_time).total_seconds())
        if diff < best_diff:
            best_diff = diff
            best_idx = i

    wmo_code = hourly.get("weather_code", [None])[best_idx]
    desc, emoji = WMO_CODES.get(wmo_code, ("Unbekannt", "❓")) if wmo_code is not None else ("", "")

    return WeatherData(
        lat=lat,
        lon=lon,
        timestamp=target_time,
        temperature_c=hourly.get("temperature_2m", [None])[best_idx],
        feels_like_c=hourly.get("apparent_temperature", [None])[best_idx],
        humidity_pct=hourly.get("relative_humidity_2m", [None])[best_idx],
        wind_speed_kmh=hourly.get("wind_speed_10m", [None])[best_idx],
        wind_gust_kmh=hourly.get("wind_gusts_10m", [None])[best_idx],
        wind_deg=hourly.get("wind_direction_10m", [None])[best_idx],
        rain_mm=hourly.get("precipitation", [None])[best_idx],
        snow_mm=hourly.get("snowfall", [None])[best_idx],
        clouds_pct=hourly.get("cloud_cover", [None])[best_idx],
        pressure_hpa=hourly.get("surface_pressure", [None])[best_idx],
        description=desc,
        icon=emoji,
    )
