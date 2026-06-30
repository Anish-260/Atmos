# Atmos Weather Dashboard - Architectural Documentation

This document describes the design principles, file structure, service layer, and data flow of the Atmos Weather system.

## System Architecture Overview

Atmos is a Django-based web application structured around a decoupled service-oriented architecture. The frontend uses a reactive Single Page Application (SPA) flow built with Vanilla JavaScript, which dynamically intercepts forms and updates components without page refreshes.

```
+------------------+       AJAX/HTTP       +--------------------+
|  Client Browser  | <-------------------> | Django Views layer |
| (app.js + HTML)  |                       |     (views.py)     |
+------------------+                       +--------------------+
         | (Leaflet Map)                              |
         v                                            v
+------------------+                       +--------------------+
|  Map Tile Proxy  |                       |  Dashboard Service |
| (Django reverse) |                       | (dashboard_service)|
+------------------+                       +--------------------+
                                                      |
                                      +---------------+---------------+
                                      |                               |
                                      v                               v
                             +-----------------+             +-----------------+
                             | Service Workers |             |   API Clients   |
                             |  (Weather, AQI, |             | (OpenWeatherMap,|
                             | Forecast, Alert)|             |  Open-Meteo,    |
                             +-----------------+             |    Pixabay)     |
                                      |                      +-----------------+
                                      v
                             +-----------------+
                             | Django Cache DB |
                             |   (30m TTL)     |
                             +-----------------+
```

---

## Directory Structure

```
Weather-App-main/
│
├── weatherproject/           # Django Configuration Folder
│   ├── settings.py           # Core settings, database configs, and keys
│   ├── urls.py               # Main project routing
│   └── wsgi.py / asgi.py     # Deployment entrypoints
│
├── weatherapp/               # Main Application Folder
│   ├── templates/            # HTML templates (index.html, offline.html)
│   ├── api_clients/          # SDK integrations for external APIs
│   │   ├── openweather.py    # Current weather and AQI API wrappers
│   │   ├── open_meteo.py     # UV and extra metrics API wrappers
│   │   └── pixabay.py        # Background photo search API wrapper
│   ├── services/             # Domain logic (decoupled from views)
│   │   ├── dashboard_service.py  # Service orchestrator (aggregates data)
│   │   ├── weather_service.py    # Fetch and scale current weather data
│   │   ├── forecast_service.py   # Format hourly and daily forecasts
│   │   ├── air_quality_service.py# Retrieve and label AQI statistics
│   │   ├── alerts_service.py     # Process threshold warning logic
│   │   ├── image_service.py      # Retrieve context city background photos
│   │   └── timezone_service.py   # Handle timezone formatting helpers
│   ├── views.py              # Controller layer mapping actions
│   ├── urls.py               # App-level routing and proxy redirects
│   ├── utils.py              # Math scaling and animation styling helpers
│   └── preferences.py        # Sessions manager for searches and favorites
│
└── static/                   # Frontend Static Assets
    ├── app.js                # Core SPA lifecycle, charts, maps, AJAX updates
    ├── style.css             # Main styling stylesheet
    ├── manifest.webmanifest  # PWA configuration
    └── service-worker.js     # PWA offline cache manager
```

---

## Service Layer & Orchestration

To maintain a clean codebase, Django views are kept extremely thin, deferring to the service layer for business logic.

- **`dashboard_service.py` (Orchestrator)**: Acts as the single entrypoint for the main dashboard content. It fetches datasets concurrently (or sequentially), converts raw API models into standardized dataclasses, aggregates alert warnings, and formats them into a single Python dictionary mapped by views.
- **`weather_service.py`**: Interacts with OpenWeatherMap. Normalizes temperature and wind metrics depending on whether metric or imperial units are selected.
- **`forecast_service.py`**: Formats hourly trends (next 24 hours) and daily forecasts (5 days) and maps temperature coordinates for Chart.js canvases.
- **`air_quality_service.py`**: Interacts with OpenWeatherMap Pollution API. Resolves raw index numbers (1-5) into UX-friendly hazard levels (Good, Fair, Moderate, Poor, Very Poor) and health advice.
- **`alerts_service.py`**: Evaluates environmental parameters to raise safety warnings (e.g. UV indices above 6 prompt skin protection notices, precipitation rates above 70% prompt rain warnings).

---

## Data Flow Lifecycle

### 1. Initial Request or Search
When a user searches for a city or uses geolocation:
- An AJAX POST/GET is dispatched by `app.js` with headers marking `'X-Requested-With': 'XMLHttpRequest'`.
- The `home` view in `views.py` intercepts the request.

### 2. Resolution and Integration
- `resolve_dashboard` determines if it is a coordinates-based search or a text-based search.
- The query values are passed to `build_weather_dashboard` in `dashboard_service.py`.
- `dashboard_service.py` polls OpenWeatherMap, Open-Meteo, and Pixabay using client wrappers inside `api_clients/`.

### 3. Caching Strategy
- To protect third-party API rate quotas, calls are hashed using coordinates or city strings via `cache_key()`.
- If cached data exists in Django's Cache database (e.g., SQLite DB), the system bypasses API requests and loads the cache.
- Cache duration is set to `CACHE_TIMEOUT_SECONDS = 1800` (30 minutes).

### 4. SPA DOM Update
- `views.py` serializes the dataclasses into a JSON response.
- `app.js` receives the JSON payload, hides the loading skeletons, updates text contents, redraws the Chart.js canvases, moves the Leaflet map center, and updates chip rows.

---

## Security & Proxies

### API Key Protection
Third-party API credentials (like OpenWeatherMap and Pixabay keys) are saved in a `.env` file on the server and loaded inside Django's `settings.py`. To prevent exposing these keys in client-side JavaScript (e.g., when requesting map tiles or weather details):
1. **No direct client API requests**: Client code never queries OpenWeatherMap.
2. **Reverse Tile Proxy**: Leaflet map requests tiles via `/map/{layer}/{z}/{x}/{y}/`. Django views catch this route, append the server-side API key, call OpenWeatherMap secretly, cache the PNG bytes, and return them as a standard image response to Leaflet.
