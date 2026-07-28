# 🌦️ Atmos --- Premium Weather Dashboard

```{=html}
<p align="center">
```
```{=html}
<h3 align="center">
```
A Modern Weather Intelligence Platform built with Django
```{=html}
</h3>
```
```{=html}
<p align="center">
```
Real-time Weather • Interactive Maps • AI Insights • Environmental
Analytics • Progressive Web App
```{=html}
</p>
```
```{=html}
</p>
```
```{=html}
<p align="center">
```
![Python](https://img.shields.io/badge/Python-3.12-blue?style=for-the-badge&logo=python)
![Django](https://img.shields.io/badge/Django-5.x-092E20?style=for-the-badge&logo=django)
![Status](https://img.shields.io/badge/Status-Live-success?style=for-the-badge)
![Render](https://img.shields.io/badge/Hosted%20on-Render-46E3B7?style=for-the-badge)
![PWA](https://img.shields.io/badge/PWA-Supported-purple?style=for-the-badge)

```{=html}
</p>
```
```{=html}
<p align="center">
```
## 🌐 Live Demo

### https://atmos-kk35.onrender.com

```{=html}
</p>
```

------------------------------------------------------------------------

## 📖 Overview

Atmos is a production-ready Django weather dashboard that combines
**real-time weather intelligence, environmental analytics, interactive
weather maps, AI-powered weather recommendations, and a modern
glassmorphism UI** into one seamless experience.

Designed with scalability and clean architecture in mind, Atmos
demonstrates production-oriented Django development practices, API
integration, caching, responsive design, Progressive Web App support,
and modular service-oriented architecture.

------------------------------------------------------------------------

# ✨ Features

### 🌍 Weather Intelligence

-   Current Weather
-   Hourly Forecast
-   5-Day Forecast
-   Air Quality Index (AQI)
-   UV Index
-   Humidity
-   Visibility
-   Wind Speed & Direction
-   Sunrise & Sunset

### 🤖 AI Assistant

-   Weather Score
-   Outdoor Comfort Score
-   Clothing Suggestions
-   Travel Advice
-   Rain Alerts
-   Hydration Advice
-   Air Quality Insights
-   UV Exposure Recommendations

### 🗺 Interactive Explorer

-   Leaflet Interactive Maps
-   Weather Overlay Layers
-   Dynamic Legends
-   Fullscreen Mode
-   Secure Tile Proxy
-   City Marker

### ⚙ Personalization

-   Favorite Cities
-   Recent Searches
-   Unit Conversion
-   Dark / Light Theme
-   Session Persistence

### 📱 Progressive Web App

-   Offline Support
-   Installable
-   Service Worker
-   Responsive Design

------------------------------------------------------------------------

# 🏗 Architecture

``` text
                Browser
                   │
                   ▼
             Django Views
                   │
          Dashboard Service
                   │
     ┌─────────────┼──────────────┐
     ▼             ▼              ▼
 Weather      Forecast       AQI Service
 Service       Service
     ▼             ▼
  OpenWeather   Open-Meteo
          \      /
           \    /
            Dashboard Context
                   │
                   ▼
 HTML + JSON + Chart.js + Leaflet
```

------------------------------------------------------------------------

# ⚡ Tech Stack

  Category      Technology
  ------------- -----------------------
  Backend       Django 5.x
  Language      Python
  Frontend      HTML, CSS, JavaScript
  Maps          Leaflet.js
  Charts        Chart.js
  Weather API   OpenWeatherMap
  UV API        Open-Meteo
  Images        Pixabay
  Deployment    Render

------------------------------------------------------------------------

# 📂 Project Structure

``` text
Atmos/
├── manage.py
├── weatherapp/
│   ├── services/
│   ├── api_clients/
│   ├── templates/
│   ├── views.py
│   ├── urls.py
│   └── preferences.py
├── weatherproject/
├── static/
└── requirements.txt
```

------------------------------------------------------------------------

# 🚀 Getting Started

``` bash
git clone <repository-url>
cd Atmos

python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux/macOS
# source .venv/bin/activate

pip install -r requirements.txt

python manage.py migrate

python manage.py runserver
```

Open **http://127.0.0.1:8000/**

------------------------------------------------------------------------

# 🌐 APIs Used

  API              Purpose
  ---------------- -----------------------------------
  OpenWeatherMap   Weather, Forecast, AQI, Map Tiles
  Open-Meteo       UV Index & Rain Probability
  Pixabay          City Background Images

------------------------------------------------------------------------

# 🔐 Security

-   Environment Variables
-   Server-side API Proxy
-   CSRF Protection
-   Session Management
-   API Response Caching
-   Secure Request Validation

------------------------------------------------------------------------

# 📈 Performance

-   10-minute server-side caching
-   AJAX-powered dashboard updates
-   Lazy map initialization
-   Lightweight Vanilla JavaScript
-   Optimized Chart.js rendering
-   Responsive layout

------------------------------------------------------------------------

# 🧪 Testing

``` bash
python manage.py check
python manage.py test weatherapp -v 2
```

------------------------------------------------------------------------

# 📸 Screenshots

> Replace these placeholders with your screenshots.

-   Dashboard
-   Current Weather
-   Interactive Map
-   AI Assistant
-   Mobile View

------------------------------------------------------------------------

# 🛣 Roadmap

-   Animated Weather Radar
-   Historical Weather Comparison
-   7-Day Forecast
-   PostgreSQL Support
-   Push Notifications
-   Background Sync
-   Pollen Forecast
-   Multi-City Dashboard

------------------------------------------------------------------------

# 🤝 Contributing

Contributions, issues, and feature requests are welcome.

1.  Fork the repository
2.  Create a feature branch
3.  Commit your changes
4.  Open a Pull Request

------------------------------------------------------------------------

# 👨‍💻 Author

**Anish**

Computer Science Student

Interested in AI, Machine Learning, Data Analytics, and Full-Stack
Development.

------------------------------------------------------------------------
## Project Reference

https://roadmap.sh/projects/weather-api-wrapper-service
-------------------------------------------------------------------------
# ⭐ Support

If you found this project useful:

-   ⭐ Star the repository
-   🍴 Fork the project
-   🛠️ Contribute improvements

------------------------------------------------------------------------

# 📄 License

This project is licensed under the MIT License.
