# Atmos Weather Dashboard - UI & UX Design Blueprint

This document details the user interface (UI) design system, layout grid, typography, cards specification, and dynamic interaction behavior for the Atmos Weather Dashboard.

---

## 1. Grid & Layout System

The Atmos layout uses a responsive CSS Grid system tailored to different viewports:

```
Desktop (≥ 1024px)   : 12-column layout (Hero = Col 12, Side-by-Side widgets = Col 6 each)
Tablet (640px-1024px): Collapses to 2-column or 1-column segments
Mobile (≤ 640px)     : Single-column stack layout (Rail scroll for hourly trends)
```

### Metrics Grid
The bottom section of the dashboard features a responsive, equal-height grid hosting 6 metrics and control cards:
- **Columns**: `grid-template-columns: repeat(3, 1fr)` on desktop, adapting to `repeat(2, 1fr)` on tablet, and `1fr` on mobile.
- **Card Spacing**: Grid gap set to `24px` on desktop, `16px` on tablet, and `12px` on mobile viewports.
- **Equal Heights**: Enforced using Flexbox inside the grid items (`display: flex; flex-direction: column; justify-content: space-between`).

---

## 2. Card Architecture (The Reusable Component Blueprint)

To maintain strict visual consistency, every single card inside the widgets section conforms to a unified structure:

```
+-------------------------------------------------------------+
|  CARD CONTAINER (Hover scale, box shadow, blur backdrop)    |
|                                                             |
|  +-------------------------------------------------------+  |
|  |  HEADER SECTION (Flex row)                            |  |
|  |  [ Icon Container ]    CARD TITLE (Uppercase, Muted)  |  |
|  +-------------------------------------------------------+  |
|                                                             |
|  +-------------------------------------------------------+  |
|  |  BODY SECTION (Flex-grow)                             |  |
|  |  PRIMARY VALUE (High contrast, bold, large size)      |  |
|  +-------------------------------------------------------+  |
|                                                             |
|  +-------------------------------------------------------+  |
|  |  FOOTER SECTION (Secondary descriptor/bar/chips)      |  |
|  |  SUPPORTING TEXT (Normal font weight, secondary color) |  |
|  |  [=== Optional Color Indicator Progress Bar ===]       |  |
|  +-------------------------------------------------------+  |
|                                                             |
+-------------------------------------------------------------+
```

---

## 3. Typography & Hierarchy

Atmos uses the **Poppins** typeface to establish a modern, clean reading hierarchy:

| Element | Font Size | Weight | Line Height | Color |
| :--- | :--- | :--- | :--- | :--- |
| **Current Temperature** | `4.5rem` | Bold (`700`) | `0.9` | Primary Ink (`--ink`) |
| **City Header (Hero)** | `2.6rem` | Bold (`700`) | `1.1` | Primary Ink (`--ink`) |
| **Section Headings** | `1.6rem` | Semi-Bold (`600`) | `1.2` | Primary Ink (`--ink`) |
| **Card Header Titles** | `0.88rem` | Semi-Bold (`600`) | `1.0` | Muted Ink (`--muted`) |
| **Card Primary Values** | `1.8rem` | Bold (`700`) | `1.2` | Primary Ink (`--ink`) |
| **Secondary Descriptions**| `0.9rem` | Regular (`400`) | `1.4` | Muted Ink (`--muted`) |

---

## 4. Specific Card Specifications

### 1. Air Quality Card
- **Icon**: Air stream symbol (`💨`) inside a tinted circle.
- **Primary Value**: Large AQI index (`1` to `5`) with status details (e.g. `2 (Fair)`).
- **Supporting Text**: Medical health instructions based on level.
- **Color Indicator**: A horizontal status bar highlighting AQI severity levels.

### 2. UV Index Card
- **Icon**: Sun symbol (`☀️`) inside a tinted circle.
- **Primary Value**: UV level float value (e.g., `6.4`).
- **Supporting Text**: Risk classification status (e.g. `High`).
- **Recommendation**: Dynamic text advising sun protection precautions based on risk levels.

### 3. Local Time Card
- **Icon**: Clock symbol (`🕒`) inside a tinted circle.
- **Primary Value**: Time representation with a seconds counter (`HH:MM:SS AM/PM`).
- **Supporting Text**: Timezone offset display in UTC syntax (e.g. `UTC+2`).

### 4. Weather Advisory Card
- **Icon**: Warning symbol (`⚠️` or context-sensitive emoji based on warning alerts).
- **Primary Value**: "Advisory Status".
- **Supporting Text**: Full text description of current AQI/weather advisory.

### 5. Favorites Card
- **Icon**: Star symbol (`⭐`) inside a tinted circle.
- **Primary Value**: Count of saved favorites (e.g. `3 Saved`).
- **Supporting Text**: Flexbox rows containing search chips with styled empty placeholder state.

### 6. Recent Searches Card
- **Icon**: Magnifying glass symbol (`🔍`) inside a tinted circle.
- **Primary Value**: Count of recent searches (e.g. `5 Recent`).
- **Supporting Text**: Chip rows with styled placeholder empty state.

---

## 5. Visual styling & Dynamic Synchronization

### Aesthetic Treatments
- **Glassmorphism**: Cards feature standard border lines (`border: 1px solid var(--stroke)`), transparent card fills (`background: var(--panel-strong)`), and frosted backdrops (`backdrop-filter: blur(14px)`) to integrate with dynamic background landscape photos.
- **Micro-Animations**: Hover movements lift cards slightly (`transform: translateY(-4px)`) and apply smooth border-glow color transitions in `220ms`.
- **Card Icon Scaling**: Hovering over cards triggers a subtle rotation and scale transition on the icon badge.

### Dynamic DOM Observer Logic
Since the page loads queries via AJAX requests without refreshing `app.js`:
1. **Clock offset updates**: A `MutationObserver` monitors attribute changes on `#detail-local-time`'s `data-timezone-offset` and calculates the time offset instantly.
2. **Dynamic UI synchronization**: Additional DOM observers capture changes inside hidden fields and dynamically translate them to update AQI status colors, UV index recommendations, and advisory warning emojis.
3. **Chip counting**: Observers on chip rows count active form buttons and update the favorites and recent searches primary badges automatically.
