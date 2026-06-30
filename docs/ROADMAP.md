# Atmos Weather Dashboard - Project Roadmap

This document serves as the roadmap and future development tracker for the Atmos Weather Dashboard.

## Current Project Phase: Phase 10 (Dashboard Polish)

```mermaid
gantt
    title Atmos Development Lifecycle
    dateFormat  YYYY-MM-DD
    section Core Features
    Phase 1: Current Weather       :done, p1, 2026-06-01, 7d
    Phase 2: Weather Details       :done, p2, 2026-06-08, 7d
    section Forecasts & Data
    Phase 3 & 4: Hourly & Daily    :done, p3, 2026-06-15, 7d
    Phase 5: AQI Integration       :done, p4, 2026-06-20, 5d
    section Analytics & Maps
    Phase 8 & 9: Charts & Maps     :done, p5, 2026-06-25, 4d
    section Polish
    Phase 10: Dashboard Redesign   :active, p6, 2026-06-29, 3d
```

---

## Roadmap Phases

### Phase 1: Current Weather System [✓]
- [x] Initial design and HTML structure.
- [x] Integration with OpenWeatherMap Current Weather API.
- [x] Geolocation integration via browser location API.
- [x] Simple temperature unit toggle (°C / °F).

### Phase 2: Weather Details & Metrics [✓]
- [x] Core atmospheric statistics implementation (Humidity, Pressure, Visibility, Wind Speed).
- [x] Sunrise & Sunset time calculations formatted in local times.
- [x] Dynamic backend caching system to optimize API rate-limiting thresholds.

### Phase 3: Hourly Forecast [✓]
- [x] 24-hour weather predictions formatted in 3-hour intervals.
- [x] Horizontal scrollable rail implementation.
- [x] Weather condition visual illustrations (icons and animations).

### Phase 4: Five-Day Forecast [✓]
- [x] Grid format displaying daily highs, lows, rain probability, and relative humidity.
- [x] Responsive flex cards mapping grid cells on standard viewports.

### Phase 5: Air Quality Index (AQI) [✓]
- [x] Integration of OpenWeatherMap Air Pollution API.
- [x] Translation of AQI level values (1-5) into verbal labels and medical guidelines.

### Phase 6: Local Time Tracking [✓]
- [x] Extraction of location timezone offset properties.
- [x] Implementation of real-time client clock updating location times.

### Phase 7: Weather Alerts & Advisory [✓]
- [x] Custom alerts engine parsing thresholds for precipitation (≥70%), AQI (≥4), and UV index (≥6).
- [x] Advisory banners dynamically rendered in the hero container.

### Phase 8: Interactive Maps [✓]
- [x] Integration of LeafletJS mapping framework.
- [x] OpenWeatherMap tile proxy endpoints rendering temperature, clouds, and rain layers.

### Phase 9: Analytics & Charts [✓]
- [x] Integration of Chart.js library.
- [x] Dual-graph panels plotting temperature curve and rain probability bars over 24 hours.

### Phase 10: Dashboard Polish & Redesign [In Progress]
- [ ] Remove all text-only placeholders and layout irregularities.
- [ ] Build a responsive grid for the bottom widgets (Air Quality, UV Index, Local Time, Weather Advisory, Favorites, and Recent Searches).
- [ ] Equalize card heights, standardize icons, and create custom indicators for AQI and UV index.
- [ ] Implement MutationObservers to ensure dynamic data flows update card styles and recommendations automatically during AJAX loads.
