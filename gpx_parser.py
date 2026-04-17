"""
GPX-Parser Modul
Liest GPX-Dateien aus Datei-Upload oder URL und extrahiert Trackpunkte.
"""

import gpxpy
import requests
import urllib3
from dataclasses import dataclass
from math import radians, sin, cos, sqrt, atan2

# SSL-Warnung unterdrücken (Unternehmensproxy)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


@dataclass
class TrackPoint:
    lat: float
    lon: float
    elevation: float | None = None


def parse_gpx_from_string(gpx_string: str) -> list[TrackPoint]:
    """Parst einen GPX-String und gibt eine Liste von TrackPoints zurück."""
    gpx = gpxpy.parse(gpx_string)
    points = []
    for track in gpx.tracks:
        for segment in track.segments:
            for point in segment.points:
                points.append(TrackPoint(
                    lat=point.latitude,
                    lon=point.longitude,
                    elevation=point.elevation,
                ))
    if not points:
        # Fallback: Routen statt Tracks
        for route in gpx.routes:
            for point in route.points:
                points.append(TrackPoint(
                    lat=point.latitude,
                    lon=point.longitude,
                    elevation=point.elevation,
                ))
    return points


def parse_gpx_from_url(url: str) -> list[TrackPoint]:
    """Lädt GPX-Daten von einer URL und parst sie."""
    resp = requests.get(url, timeout=30, verify=False)
    resp.raise_for_status()
    return parse_gpx_from_string(resp.text)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Berechnet die Entfernung zwischen zwei Koordinaten in km (Haversine)."""
    R = 6371.0
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return R * c


def compute_cumulative_distances(points: list[TrackPoint]) -> list[float]:
    """Berechnet kumulative Distanzen entlang der Route in km."""
    distances = [0.0]
    for i in range(1, len(points)):
        d = haversine_km(
            points[i - 1].lat, points[i - 1].lon,
            points[i].lat, points[i].lon,
        )
        distances.append(distances[-1] + d)
    return distances


def simplify_track(points: list[TrackPoint], max_points: int = 200) -> list[int]:
    """
    Gibt Indizes von gleichmäßig verteilten Punkten zurück,
    um die Anzahl der API-Aufrufe zu reduzieren.
    """
    if len(points) <= max_points:
        return list(range(len(points)))
    step = (len(points) - 1) / (max_points - 1)
    indices = [round(i * step) for i in range(max_points)]
    # Sicherstellen, dass der letzte Punkt enthalten ist
    if indices[-1] != len(points) - 1:
        indices[-1] = len(points) - 1
    return indices
