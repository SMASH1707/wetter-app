"""
Routen-Berechnung Modul
Berechnet Ankunftszeiten entlang der Route basierend auf
Startzeit und Durchschnittsgeschwindigkeit.
"""

from datetime import datetime, timedelta
from gpx_parser import TrackPoint, compute_cumulative_distances, simplify_track


def compute_route_schedule(
    points: list[TrackPoint],
    start_time: datetime,
    avg_speed_kmh: float,
    max_weather_points: int = 50,
) -> list[dict]:
    """
    Berechnet den Zeitplan entlang der Route.

    Returns:
        Liste von dicts mit 'lat', 'lon', 'elevation', 'distance_km',
        'timestamp', 'elapsed_hours'.
    """
    distances = compute_cumulative_distances(points)
    total_distance = distances[-1]

    # Reduziere Punkte für Wetter-Abfragen
    indices = simplify_track(points, max_points=max_weather_points)

    schedule = []
    for idx in indices:
        pt = points[idx]
        dist_km = distances[idx]
        elapsed_h = dist_km / avg_speed_kmh if avg_speed_kmh > 0 else 0
        timestamp = start_time + timedelta(hours=elapsed_h)

        schedule.append({
            "index": idx,
            "lat": pt.lat,
            "lon": pt.lon,
            "elevation": pt.elevation,
            "distance_km": round(dist_km, 2),
            "elapsed_hours": round(elapsed_h, 2),
            "timestamp": timestamp,
        })

    return schedule


def get_route_summary(points: list[TrackPoint], distances: list[float]) -> dict:
    """Gibt eine Zusammenfassung der Route zurück."""
    total_distance = distances[-1]
    elevations = [p.elevation for p in points if p.elevation is not None]

    summary = {
        "total_distance_km": round(total_distance, 2),
        "num_points": len(points),
    }

    if elevations:
        summary["elevation_min"] = round(min(elevations), 1)
        summary["elevation_max"] = round(max(elevations), 1)
        summary["elevation_gain"] = round(
            sum(max(0, elevations[i] - elevations[i - 1]) for i in range(1, len(elevations))), 1
        )
        summary["elevation_loss"] = round(
            sum(max(0, elevations[i - 1] - elevations[i]) for i in range(1, len(elevations))), 1
        )

    return summary
