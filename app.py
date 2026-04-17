"""
GPX Route Weather Analyzer – Streamlit App
Lädt eine GPX-Route, fragt Startzeit und Geschwindigkeit ab
und zeigt das Wetter entlang der Route an.
"""

import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import folium
from datetime import datetime, date, time, timedelta

from gpx_parser import (
    parse_gpx_from_string,
    parse_gpx_from_url,
    compute_cumulative_distances,
)
from route_calculator import compute_route_schedule, get_route_summary
from weather_api import fetch_forecast_openmeteo, WeatherData

# ─── Seitenkonfiguration ────────────────────────────────────────────
st.set_page_config(
    page_title="GPX Route Wetter-Analyse",
    page_icon="🌦️",
    layout="wide",
)

st.title("🚴 GPX Route Wetter-Analyse")
st.markdown(
    "Lade eine GPX-Route, gib Startzeit und Durchschnittsgeschwindigkeit ein "
    "und erhalte die Wettervorhersage entlang deiner Strecke."
)

# ─── Sidebar: Einstellungen ─────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Einstellungen")
    st.caption("Wetterdaten von [Open-Meteo.com](https://open-meteo.com/) – kostenlos, kein API-Key nötig.")

    st.divider()
    st.subheader("🕐 Fahrtparameter")

    start_date = st.date_input("Startdatum", value=date.today())
    start_time_input = st.time_input("Startzeit", value=time(8, 0))
    avg_speed = st.number_input(
        "Ø Geschwindigkeit (km/h)",
        min_value=1.0,
        max_value=200.0,
        value=30.0,
        step=1.0,
    )

    max_weather_pts = st.slider(
        "Max. Wetter-Abfragepunkte",
        min_value=5,
        max_value=100,
        value=30,
        help="Mehr Punkte = genauer, aber mehr API-Calls.",
    )

# ─── GPX-Upload ─────────────────────────────────────────────────────
st.header("📂 GPX-Route laden")

upload_tab, url_tab = st.tabs(["Datei hochladen", "Von URL laden"])

gpx_string = None

with upload_tab:
    uploaded_file = st.file_uploader(
        "GPX-Datei auswählen",
        type=["gpx"],
        accept_multiple_files=False,
    )
    if uploaded_file is not None:
        gpx_string = uploaded_file.read().decode("utf-8")

with url_tab:
    gpx_url = st.text_input("GPX-URL eingeben")
    if gpx_url and st.button("URL laden"):
        try:
            with st.spinner("Lade GPX von URL …"):
                points = parse_gpx_from_url(gpx_url)
                if points:
                    st.success(f"{len(points)} Punkte geladen.")
                    # Merke Punkte im Session-State
                    st.session_state["points_from_url"] = points
                else:
                    st.error("Keine Trackpunkte in der GPX-Datei gefunden.")
        except Exception as e:
            st.error(f"Fehler beim Laden: {e}")

# ─── Punkte extrahieren ─────────────────────────────────────────────
points = None

if gpx_string:
    try:
        points = parse_gpx_from_string(gpx_string)
    except Exception as e:
        st.error(f"Fehler beim Parsen der GPX-Datei: {e}")

if points is None and "points_from_url" in st.session_state:
    points = st.session_state["points_from_url"]

if points is None:
    st.info("Bitte eine GPX-Datei hochladen oder eine URL eingeben.")
    st.stop()

if len(points) < 2:
    st.warning("Die GPX-Datei muss mindestens 2 Trackpunkte enthalten.")
    st.stop()

# ─── Routenübersicht ────────────────────────────────────────────────
distances = compute_cumulative_distances(points)
summary = get_route_summary(points, distances)

st.header("📊 Routenübersicht")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Distanz", f"{summary['total_distance_km']} km")
col2.metric("Punkte", summary["num_points"])

estimated_hours = summary["total_distance_km"] / avg_speed
est_h = int(estimated_hours)
est_m = int((estimated_hours - est_h) * 60)
col3.metric("Geschätzte Dauer", f"{est_h}h {est_m}min")

if "elevation_gain" in summary:
    col4.metric("Höhenmeter ↑", f"{summary['elevation_gain']} m")

if "elevation_min" in summary and "elevation_max" in summary:
    st.caption(
        f"Höhe: {summary['elevation_min']} m – {summary['elevation_max']} m | "
        f"Anstieg: {summary.get('elevation_gain', '–')} m | "
        f"Abstieg: {summary.get('elevation_loss', '–')} m"
    )

# ─── Karte ───────────────────────────────────────────────────────────
st.header("🗺️ Routenkarte")

center_lat = (points[0].lat + points[-1].lat) / 2
center_lon = (points[0].lon + points[-1].lon) / 2

m = folium.Map(location=[center_lat, center_lon], zoom_start=10)

route_coords = [(p.lat, p.lon) for p in points]
folium.PolyLine(route_coords, color="blue", weight=3, opacity=0.8).add_to(m)

# Start- und Endmarker
folium.Marker(
    [points[0].lat, points[0].lon],
    popup="Start",
    icon=folium.Icon(color="green", icon="play"),
).add_to(m)
folium.Marker(
    [points[-1].lat, points[-1].lon],
    popup="Ziel",
    icon=folium.Icon(color="red", icon="stop"),
).add_to(m)

components.html(m._repr_html_(), height=520)

# ─── Wetter abrufen ─────────────────────────────────────────────────
st.header("🌦️ Wettervorhersage entlang der Route")

start_datetime = datetime.combine(start_date, start_time_input)

if st.button("🔍 Wetter abrufen", type="primary", use_container_width=True):
    schedule = compute_route_schedule(
        points, start_datetime, avg_speed, max_weather_points=max_weather_pts
    )

    progress = st.progress(0, text="Wetterdaten werden abgerufen …")
    weather_results: list[WeatherData] = []

    total = len(schedule)
    for i, sched_pt in enumerate(schedule):
        w = fetch_forecast_openmeteo(
            lat=sched_pt["lat"],
            lon=sched_pt["lon"],
            target_time=sched_pt["timestamp"],
        )
        if w:
            weather_results.append(w)
        progress.progress((i + 1) / total, text=f"Punkt {i + 1}/{total} …")

    progress.empty()

    if not weather_results:
        st.error("Keine Wetterdaten empfangen.")
        st.stop()

    st.success(f"✅ {len(weather_results)} Wetterpunkte abgerufen.")

    # ─── Wetter-Tabelle ─────────────────────────────────────────────
    rows = []
    for w, s in zip(weather_results, schedule):
        rows.append({
            "km": s["distance_km"],
            "Zeit": s["timestamp"].strftime("%H:%M"),
            "Temp (°C)": w.temperature_c,
            "Gefühlt (°C)": w.feels_like_c,
            "Wind (km/h)": round(w.wind_speed_kmh, 1) if w.wind_speed_kmh else None,
            "Böen (km/h)": round(w.wind_gust_kmh, 1) if w.wind_gust_kmh else None,
            "Richtung": w.wind_direction_str,
            "Regen (mm)": w.rain_mm,
            "Wolken (%)": w.clouds_pct,
            "Feuchte (%)": w.humidity_pct,
            "Druck (hPa)": w.pressure_hpa,
            "Beschreibung": w.description,
        })

    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)

    # ─── Wetter-Diagramme ───────────────────────────────────────────
    st.subheader("📈 Temperaturverlauf")
    chart_df = df[["km", "Temp (°C)", "Gefühlt (°C)"]].set_index("km")
    st.line_chart(chart_df)

    st.subheader("💨 Windverlauf")
    wind_df = df[["km", "Wind (km/h)", "Böen (km/h)"]].set_index("km")
    st.line_chart(wind_df)

    st.subheader("🌧️ Niederschlag")
    rain_df = df[["km", "Regen (mm)"]].set_index("km")
    st.bar_chart(rain_df)

    # ─── Wetter-Marker auf Karte ────────────────────────────────────
    st.subheader("🗺️ Wetter auf der Karte")
    m2 = folium.Map(location=[center_lat, center_lon], zoom_start=10)
    folium.PolyLine(route_coords, color="blue", weight=3, opacity=0.8).add_to(m2)

    for w, s in zip(weather_results, schedule):
        popup_html = (
            f"<b>km {s['distance_km']}</b> – {s['timestamp'].strftime('%H:%M')}<br>"
            f"{w.icon} {w.description}<br>"
            f"🌡️ {w.temperature_c}°C (gefühlt {w.feels_like_c}°C)<br>"
            f"💨 {round(w.wind_speed_kmh, 1) if w.wind_speed_kmh else '–'} km/h {w.wind_direction_str}<br>"
            f"🌧️ {w.rain_mm} mm | ☁️ {w.clouds_pct}%"
        )

        folium.Marker(
            [w.lat, w.lon],
            popup=folium.Popup(popup_html, max_width=250),
        ).add_to(m2)

    components.html(m2._repr_html_(), height=520)
