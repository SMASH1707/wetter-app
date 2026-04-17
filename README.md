# GPX Route Wetter-Analyse 🚴🌦️

Streamlit-Web-App, die eine GPX-Route einliest, Startzeit und Durchschnittsgeschwindigkeit abfragt und das Wetter entlang der Strecke via **OpenWeatherMap** anzeigt.

## Features

- GPX-Datei hochladen oder per URL laden
- Automatische Berechnung der Ankunftszeit an jedem Routenpunkt
- Wetter-Vorhersage (Temperatur, Wind, Regen, Wolken, …) für jeden Punkt
- Interaktive Karte mit Wetter-Icons (Folium)
- Diagramme für Temperatur, Wind und Niederschlag

## Voraussetzungen

- Python 3.11+
- OpenWeatherMap API-Key (kostenlos: https://openweathermap.org/api)

## Installation

```bash
pip install -r requirements.txt
```

## Starten

```bash
streamlit run app.py
```

Die App öffnet sich im Browser unter `http://localhost:8501`.

## Projektstruktur

| Datei                | Beschreibung                              |
|----------------------|-------------------------------------------|
| `app.py`             | Streamlit Haupt-App (UI)                  |
| `gpx_parser.py`      | GPX-Dateien parsen, Distanzberechnung     |
| `weather_api.py`     | OpenWeatherMap API-Anbindung              |
| `route_calculator.py`| Zeitplan- und Höhenberechnung             |
| `requirements.txt`   | Python-Abhängigkeiten                     |
| `Wetter_app.yaml`    | Ursprüngliche App-Spezifikation           |

## Nutzung

1. App starten (`streamlit run app.py`)
2. API-Key in der Sidebar eingeben
3. GPX-Datei hochladen oder URL eingeben
4. Startdatum, Startzeit und Ø-Geschwindigkeit einstellen
5. „Wetter abrufen" klicken
