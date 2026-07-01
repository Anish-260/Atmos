# Atmos — Premium Weather Dashboard

A premium, commercial-quality weather application. Combines real-time weather data, interactive mapping, AI-generated insights, and glassmorphism design intoYou are a senior full-stack Django developer. Analyze the entire project before making changes. Do not introduce regressions. Maintain existing UI/UX while improving functionality.

Issues to Fix
1. Fix Spelling Error
Locate every occurrence of "Favourite".
Correct any incorrect spelling (e.g., "Favouite", "Favoruite", etc.).
Use one spelling consistently throughout the application.
If targeting an international audience, use "Favourite" (British English).
If targeting US English, use "Favorite" consistently. a single Django-powered dashboard.

---

## Features

### Search & Location
- City search by name, `City,COUNTRY` format, or browser geolocation
- Mixed-case and multi-word city names normalised automatically
- Inline validation with user-friendly error messages
- Recent searches and favourite cities stored per session

### Current Weather
- Temperature, feels like, humidity, wind speed and direction
- Atmospheric pressure, visibility, AQI, and UV index
- Sunrise and sunset times
- Animated weather condition icons

### Forecast
- 24-hour hourly forecast rail with rain probability badges
- 5-day daily forecast with high/low temperatures
- Temperature trend line chart with gradient fill (Chart.js)
- Rain probability area chart with percentage tooltips (Chart.js)

### Today's Highlights
- High / Low temperature
- Feels Like, Humidity, Wind Speed, Visibility
- Displayed in a 3×2 responsive highlight grid

### Atmos AI Assistant
- Rule-based weather intelligence — no external AI API calls
- Weather Score and Outdoor Comfort Score (0–100)
- 8 advisory categories: Today's Summary, Travel, Clothing, Outdoor Activities, Rain, UV, Air Quality, Hydration

### Interactive Weather Explorer (Map)
- Leaflet.js map at 500 px height
- 5 real-time weather overlay layers: Clouds, Precipitation, Temperature, Wind, Pressure
- Cross-fade layer switching with animated transitions
- Dynamic colour-gradient legend that updates per active layer
- City marker pinned to searched location
- Fullscreen toggle with Leaflet size invalidation
- All map tiles proxied server-side — API key never exposed in HTML

### Environmental Panel
- Air Quality Index with advisory label
- UV Index with exposure label (Low → Extreme)
- Humidity and Visibility summary widgets
- Live local time clock synced to city timezone offset

### Preferences & Session
- Favourite cities: add, remove, persist across requests
- Recent searches: auto-deduplicated, capped list
- Unit preference (°C / °F) remembered per session
- Dark / light theme toggle persisted in `localStorage`

### Performance & PWA
- API responses cached for 10 minutes server-side
- Layout-matching loading skeletons prevent cumulative layout shift
- Progressive Web App: manifest, service worker, offline fallback page
- Asset cache-busting via version string on static files

### Accessibility
- Skip-to-content link
- `aria-label`, `aria-live`, `role` attributes on interactive elements
- Screen-reader-only labels (`sr-only`) on icon-only buttons
- Semantic HTML5 structure throughout

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Django 5.x |
| Weather Data | OpenWeatherMap API (current, forecast, AQI, map tiles) |
| UV / Rain Data | Open-Meteo API (no key required) |
| City Images | Pixabay API |
| Maps | Leaflet.js 1.9.4 |
| Charts | Chart.js (CDN) |
| Fonts | Google Fonts — Poppins |
| Styling | Vanilla CSS with CSS custom properties |
| Frontend JS | Vanilla ES5+ IIFE (no build step) |

---

## Project Structure

```text
Weather-App-main/
├── manage.py
├── .env                          # API keys (not committed)
├── static/
│   ├── app.js                    # All frontend logic (SPA-style XHR, charts, map, theme)
│   ├── style.css                 # Design system, glassmorphism, animations, responsive
│   ├── manifest.webmanifest      # PWA manifest
│   └── service-worker.js         # Offline caching strategy
├── weatherapp/
│   ├── config.py                 # Centralised settings and constants
│   ├── exceptions.py             # Custom exception types
│   ├── utils.py                  # City normalisation, unit conversion helpers
│   ├── preferences.py            # Session-backed favourites, recents, unit, last city
│   ├── views.py                  # Request routing, context assembly, tile proxy, error pages
│   ├── urls.py                   # URL patterns
│   ├── tests.py                  # 15-test suite
│   ├── api_clients/
│   │   ├── open_meteo.py         # UV and precipitation probability client
│   │   └── pixabay.py            # City image client
│   ├── services/
│   │   ├── dashboard_service.py  # Orchestrates all sub-services into one context dict
│   │   ├── weather_service.py    # Current weather, unit conversion, map layer metadata
│   │   ├── forecast_service.py   # Hourly/daily forecast formatting and chart datasets
│   │   ├── air_quality_service.py# AQI fetch and label assignment
│   │   ├── image_service.py      # City background image selection with relevance filter
│   │   └── alerts_service.py     # Rule-based weather alert generation
│   └── templates/weatherapp/
│       ├── index.html            # Main dashboard template
│       ├── offline.html          # PWA offline fallback
│       ├── 404.html
│       └── 500.html
└── weatherproject/
    ├── settings.py
    └── urls.py
```

---

## API Configuration

Create `.env` in the project root:

```env
OPENWEATHERMAP_API_KEY=your_openweathermap_api_key_here
PIXABAY_API_KEY=your_pixabay_api_key_here
```

- **OpenWeatherMap** — current weather, 5-day forecast, AQI, and weather map tiles
- **Open-Meteo** — UV index and hourly precipitation probability (no API key required)
- **Pixabay** — city background images with resolution and relevance filtering

API keys are loaded from `.env` at startup and never rendered into any HTML page. Map tiles are proxied through Django at `/map-tile/<layer>/<z>/<x>/<y>.png`.

---

## Run Locally

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux

# 2. Install dependencies
pip install django requests

# 3. Apply migrations
python manage.py migrate

# 4. Start the development server
python manage.py runserver
```

Open: **http://127.0.0.1:8000/**

---

## Tests

```bash
# System check
python manage.py check

# Full test suite (verbose)
python manage.py test weatherapp -v 2
```

The 15-test suite covers:

- City input validation (empty, invalid characters, injection)
- API error handling (401, 404, 429, 500, network timeout)
- Unit conversion (metric ↔ imperial)
- Forecast formatting and chart dataset construction
- AQI and environmental metric parsing
- Weather map tile proxy routing
- Favourites and recent searches session logic
- City image selection and relevance filtering
- PWA routes (service worker, offline page)
- Full dashboard render smoke test

---

## Architecture Notes

### Backend — Service Layer

The backend is organised as a pipeline of focused single-responsibility services:

```
views.py → dashboard_service.py → weather_service.py
                               → forecast_service.py
                               → air_quality_service.py
                               → image_service.py
                               → alerts_service.py
                               → open_meteo client
```

All external API calls are cached for 10 minutes using Django's cache framework. Cache keys are scoped by city/coordinates and unit to prevent cross-contamination.

### Frontend — `app.js`

A single self-contained IIFE with no framework or build tooling:

- **XHR search** — Submits via `fetch()` with `X-Requested-With: XMLHttpRequest`. Django returns JSON when this header is present. A request counter prevents stale responses from overwriting newer ones.
- **Charts** — Two Chart.js instances (`tempChartInstance`, `rainChartInstance`) created from the `chart-data` JSON script tag injected by Django. Instances are safely destroyed before recreation on every update.
- **Leaflet map** — Single `mapInstance` initialised lazily on first city load. Layer switching uses `setUrl()` with a 260 ms cross-fade opacity transition. Fullscreen toggles `position: fixed` with a deferred `invalidateSize()` call.
- **AI Assistant** — Pure rule-based scoring engine, no external API. Reads weather values already in the dashboard and computes two scores plus 8 advisory strings.
- **Theme** — Stored in `localStorage` under `weather-theme`. Applied to `document.documentElement.dataset.theme` and re-evaluated on chart recreation.

### Security

- OpenWeatherMap API key is server-side only — loaded from environment, used in the backend proxy, never written to any HTML or JS file.
- Pixabay API key follows the same pattern.
- CSRF tokens are included on all POST forms and XHR requests.

---

## Future Plans

### UI & Experience
- [ ] **Dynamic page title** — Update `<title>` and `document.title` to reflect the currently viewed city (e.g. `Atmos — Paris, FR`)
- [ ] **Sunrise / sunset visualiser** — Replace the plain text values with an animated arc progress bar in the Hero card
- [ ] **Animated weather particles** — Render SVG rain droplets, snowflakes, or wind streaks behind the hero icon based on the active weather condition
- [ ] **Hourly chart tooltip crosshair** — Add a shared vertical crosshair across both analytics charts that synchronises on hover

### Data & Intelligence
- [ ] **7-day extended forecast** — Extend the daily forecast to 7 days using Open-Meteo's extended range endpoint (no additional API key required)
- [ ] **Historical weather comparison** — Show today's temperature against the 30-year monthly average for the city
- [ ] **Feels-like heatmap** — Colour-code hourly forecast cards by perceived temperature using a warm-to-cool gradient scale
- [ ] **Pollen and allergy index** — Integrate Open-Meteo's pollen forecast for grass, tree, and weed counts

### Map Explorer
- [ ] **Animated radar loop** — Cycle through the last 3 hours of precipitation tiles as a time-lapse animation
- [ ] **Search-radius circle overlay** — Draw a configurable radius ring around the city marker
- [ ] **iOS safe-area support** — Apply `env(safe-area-inset-bottom)` padding to fullscreen map for iPhone home-indicator clearance

### Favourites & Personalisation
- [ ] **Favourites toggle via XHR** — Convert the heart button from a page-reload POST to an in-place XHR update, matching the search interaction model
- [ ] **Multi-city dashboard** — Render a compact summary widget for each saved favourite city on the landing page
- [ ] **Map layer memory** — Persist the last active weather layer in `localStorage` and restore it on next visit

### Backend & Performance
- [ ] **Pressure layer in config** — Move `'pressure_new': 'Pressure'` permanently into `MAP_LAYERS` in `config.py` to eliminate the runtime monkey-patch in `views.py`
- [ ] **Chart.js load guard** — Replace cross-origin `defer` with a `DOMContentLoaded` readiness check to guarantee Chart.js is available before `app.js` executes
- [ ] **Rate-limit handling** — Surface a user-friendly message when the OpenWeatherMap API returns HTTP 429 instead of showing a generic error
- [ ] **PostgreSQL support** — Add production database configuration to support deployment on platforms such as Railway or Render

### PWA & Offline
- [ ] **Background sync** — Queue a city search while offline and replay it automatically when connectivity is restored
- [ ] **Push notifications** — Send a daily weather briefing via the Web Push API using the service worker
- [ ] **Install prompt** — Show a custom "Add to Home Screen" prompt banner on mobile after the second visit
