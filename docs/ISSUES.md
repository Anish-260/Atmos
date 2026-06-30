# Atmos Weather Dashboard - Issue Tracker

This document tracks identified bugs, layout vulnerabilities, accessibility gaps, and visual debt inside the Atmos project, focusing on the Dashboard Widgets redesign.

---

## Current Sprint Tasks & Redesign Issues

### Issue #1: Dashboard Widgets are Plain Text [Status: Active]
- **Severity**: High
- **Description**: The Weather Advisory and Local Time widgets display raw data inside simple inline strings without card boundaries, background panels, or clear spacing.
- **Remedy**: Encapsulate all elements in a standard `.widget-card-new` class with consistent paddings, borders, shadow styles, and frosted glass backdrops.

### Issue #2: Missing Critical Metric Cards [Status: Active]
- **Severity**: High
- **Description**: Key environmental health data—specifically the Air Quality Index (AQI) and the UV Index—do not exist as widgets in the dashboard. They are only shown as plain text in the metrics list at the top.
- **Remedy**: Create two new cards (Air Quality and UV Index) in the widgets section. Provide custom icons, risk status labels, dynamic action advisories, and color-coded level indicators.

### Issue #3: Broken Responsive Spans and Layout Gaps [Status: Active]
- **Severity**: High
- **Description**: The layout uses a hardcoded 12-column grid. Explicit column spans (`span 8`, `span 4`, `span 6`) lead to grid voids and uneven card heights on medium viewports and tablet screens.
- **Remedy**: Redesign the layout container to use a responsive CSS Grid using `repeat(auto-fit, minmax(320px, 1fr))` for fluid grid scaling.

### Issue #4: Unstyled Empty State Placeholders [Status: Active]
- **Severity**: Medium
- **Description**: The favorite and recent search modules render a plain-text string (`"No favorites yet"`) when empty, breaking layout uniformity.
- **Remedy**: Style empty states as low-opacity, dotted-border placeholder chips that fit within the layout grid.

### Issue #5: Static Clock Offset on AJAX City Queries [Status: Active]
- **Severity**: High
- **Description**: When a user searches for a new city via AJAX, the local clock timezone offset updates on the server but is not propagated to the clock, resulting in static or incorrect times unless the page is refreshed.
- **Remedy**: Observe modifications to the `#detail-local-time` attribute `data-timezone-offset` using a `MutationObserver` and recalculate the clock instantly.

### Issue #6: Lack of Semantic HTML and Accessibility [Status: Active]
- **Severity**: Critical
- **Description**: The bottom widgets section uses non-semantic layout tags (`<span>`, `<strong>`) instead of semantic headers and text. Focus states and ARIA descriptions are missing, blocking screen readers.
- **Remedy**: Use article containers with clear ARIA landmarks and link card headers to components using `aria-labelledby`. Ensure interactive buttons/chips feature clear hover and focus indicator states.
