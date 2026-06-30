from typing import Any, Dict, Optional, Tuple
from django.core.cache import cache

from ..config import settings
from ..api_clients.open_meteo import fetch_open_meteo_raw
from ..utils import (
    normalize_unit,
    unit_labels,
)
from .weather_service import (
    fetch_current_weather,
    apply_units_to_weather,
    build_map_layers,
    cache_key,
)
from .forecast_service import (
    fetch_forecast,
    format_hourly_forecast,
    format_daily_forecast,
    build_charts,
    forecast_cache_value,
)
from .air_quality_service import safe_air_quality
from .image_service import get_best_city_image
from .alerts_service import generate_weather_alerts


def fetch_open_meteo(latitude: float, longitude: float) -> Dict[str, Any]:
    """Helper wrapper for fetching raw open meteo UV details (cached in dashboard flow)."""
    c_key = cache_key('open-meteo', forecast_cache_value(latitude, longitude))
    cached_data = cache.get(c_key)
    if cached_data:
        return cached_data

    data = fetch_open_meteo_raw(latitude, longitude)
    cache.set(c_key, data, settings.CACHE_TIMEOUT_SECONDS)
    return data


def format_environmental_data(data: Dict[str, Any], fallback_rain_probability: int) -> Dict[str, Any]:
    """Format UV index and rain probability from Open-Meteo data."""
    hourly = data.get('hourly') or {}
    uv_values = [value for value in hourly.get('uv_index', [])[:8] if value is not None]
    rain_values = [value for value in hourly.get('precipitation_probability', [])[:8] if value is not None]
    uv_index = round(float(max(uv_values)), 1) if uv_values else 'N/A'
    
    def get_uv_label(val: Any) -> str:
        if val == 'N/A':
            return 'Unavailable'
        number = float(val)
        if number < 3:
            return 'Low'
        if number < 6:
            return 'Moderate'
        if number < 8:
            return 'High'
        if number < 11:
            return 'Very High'
        return 'Extreme'

    rain_probability = int(max(rain_values)) if rain_values else fallback_rain_probability
    return {'uv_index': uv_index, 'uv_label': get_uv_label(uv_index), 'rain_probability': rain_probability}


def build_weather_dashboard(
    unit: str,
    city_query: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> Dict[str, Any]:
    """Build the complete dashboard by orchestrating all specialized sub-services."""
    unit = normalize_unit(unit)
    
    # 1. Fetch current weather
    current_metric = fetch_current_weather(city_query=city_query, latitude=latitude, longitude=longitude)
    lat = float(current_metric.latitude)
    lon = float(current_metric.longitude)
    
    # 2. Fetch forecast
    forecast_data = fetch_forecast(lat, lon)
    
    # 3. Format forecasts
    hourly = format_hourly_forecast(forecast_data, current_metric.timezone_offset, unit)
    daily = format_daily_forecast(forecast_data, current_metric.timezone_offset, unit)
    
    # 4. Fetch environmental details
    fallback_rain = hourly[0].rain_probability if hourly else 0
    open_meteo_data = fetch_open_meteo(lat, lon)
    environmental = format_environmental_data(open_meteo_data, fallback_rain)
    
    # 5. Apply units conversions to weather representation
    current = apply_units_to_weather(current_metric, unit)
    
    # 6. Fetch air pollution details
    aqi_data = safe_air_quality(lat, lon)
    
    # 7. Generate weather alerts based on metrics
    environmental_dict = dict(environmental)
    aqi_dict = {
        'aqi': aqi_data.aqi,
        'label': aqi_data.label,
        'advice': aqi_data.advice
    }
    alerts = generate_weather_alerts(environmental_dict, aqi_dict)
    
    # 8. Compile charts datasets
    charts = build_charts(hourly, daily)
    
    # 9. Build maps spec
    map_spec = build_map_layers(lat, lon)

    # 10. Fetch backdrop photo
    image_url = get_best_city_image(current.city)

    # Convert dataclasses/objects to dictionary matching templates expectations
    weather_dict = {
        'city': current.city,
        'query': current.query,
        'country': current.country,
        'description': current.description,
        'icon': current.icon,
        'icon_url': current.icon_url,
        'animated_icon_class': current.animated_icon_class,
        'temperature_c': current.temperature_c,
        'feels_like_c': current.feels_like_c,
        'humidity': current.humidity,
        'pressure': current.pressure,
        'wind_speed_ms': current.wind_speed_ms,
        'visibility': current.visibility,
        'sunrise': current.sunrise,
        'sunset': current.sunset,
        'latitude': current.latitude,
        'longitude': current.longitude,
        'timezone_offset': current.timezone_offset,
        'date': current.date,
        'temperature': current.temperature,
        'feels_like': current.feels_like,
        'wind_speed': current.wind_speed,
        'temperature_unit': current.temperature_unit,
        'wind_unit': current.wind_unit,
    }

    hourly_dicts = [{
        'time': item.time,
        'temperature': item.temperature,
        'temperature_unit': item.temperature_unit,
        'icon_url': item.icon_url,
        'description': item.description,
        'rain_probability': item.rain_probability,
        'animated_icon_class': item.animated_icon_class,
    } for item in hourly]

    daily_dicts = [{
        'label': item.label,
        'date': item.date,
        'high': item.high,
        'low': item.low,
        'temperature_unit': item.temperature_unit,
        'humidity': item.humidity,
        'rain_probability': item.rain_probability,
        'description': item.description,
        'icon_url': item.icon_url,
    } for item in daily]

    aqi_dict_full = {
        'aqi': aqi_data.aqi,
        'label': aqi_data.label,
        'advice': aqi_data.advice,
        'pm25': aqi_data.pm25,
        'pm10': aqi_data.pm10,
    }

    charts_dict = {
        'hourly_labels': charts.hourly_labels,
        'hourly_temperatures': charts.hourly_temperatures,
        'hourly_rain': charts.hourly_rain,
        'daily_labels': charts.daily_labels,
        'daily_highs': charts.daily_highs,
        'daily_lows': charts.daily_lows,
    }

    map_layers_dict = [{
        'key': layer.key,
        'label': layer.label,
        'z': layer.z,
        'x': layer.x,
        'y': layer.y,
    } for layer in map_spec.layers]

    map_dict = {
        'latitude': map_spec.latitude,
        'longitude': map_spec.longitude,
        'zoom': map_spec.zoom,
        'x': map_spec.x,
        'y': map_spec.y,
        'layers': map_layers_dict,
    }

    alert_message = ""
    show_alert = False
    if alerts:
        alert_message = " &middot; ".join(alerts)
        show_alert = True

    return {
        'weather': weather_dict,
        'hourly_forecast': hourly_dicts,
        'daily_forecast': daily_dicts,
        'air_quality': aqi_dict_full,
        'environmental': environmental,
        'charts': charts_dict,
        'map': map_dict,
        'image_url': image_url,
        'unit': unit,
        'unit_labels': unit_labels(unit),
        'show_alert': show_alert,
        'alert_message': alert_message,
    }
