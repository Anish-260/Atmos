# Atmos Weather Dashboard - Changelog

All notable changes to the Atmos Weather Dashboard project are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.2.0] - 2026-06-29 (Upcoming - Dashboard Polish Release)

### Added
- Created a brand-new responsive CSS Grid layout for the bottom widgets section.
- Added dedicated metric cards for **Air Quality** and **UV Index** within the widgets section.
- Added custom indicator bars displaying risk ratings for AQI and UV levels.
- Implemented real-time dynamic observer logic using HTML-level `MutationObserver`s to sync city data with:
  - Local clocks and timezone offsets.
  - Active warning alert emojis.
  - UV protection recommendations.
  - Search/favorite chip counters.
- Added semantic iconography and clean text structure (`Icon`, `Title`, `Primary Value`, `Supporting Text`) across all bottom cards.
- Integrated comprehensive documentation folder (`docs/ROADMAP.md`, `docs/ARCHITECTURE.md`, `docs/UI_BLUEPRINT.md`, `docs/CHANGELOG.md`, `docs/ISSUES.md`).

### Changed
- Refined recent searches and favorites cards to use structured chip outlines and clean low-opacity empty states.
- Standardized grid card heights (`min-height: 190px`) and flex allocations.
- Realigned the Leaflet interactive map as a full-width premium card at the base of the dashboard section.

### Fixed
- Fixed layout empty placeholder issues that previously left awkward blank columns or raw text spans.
- Resolved visual hierarchy issues where widget statistics were displayed as plain un-styled text.

---

## [1.1.0] - 2026-06-25

### Added
- Integrated **Chart.js** graphing support, plotting temperature curves and rain probability bars for the next 24 hours.
- Integrated **LeafletJS** maps with custom controls to view rain, temperature, and cloud overlays.
- Implemented a Django server-side reverse map tile proxy endpoint (`/map/{layer}/{z}/{x}/{y}/`) to prevent exposing OWM API keys in browser JavaScript.
- Added basic background caching (30-minute TTL) inside Python services to protect external API rate limits.
- Added geolocation support using the browser's native location services.

---

## [1.0.0] - 2026-06-10

### Added
- Initial project structure.
- Basic current weather display for searched cities.
- Temperature toggles supporting both Celsius and Fahrenheit conversions.
- Basic background landscape imagery based on current location names.
