from typing import Any, Dict, List
from django.core.cache import cache

from ..config import settings
from ..api_clients.openweather import fetch_forecast_raw
from ..utils import (
    convert_temperature,
    animated_icon_class,
    unit_labels,
)
from .timezone_service import format_local_time
from .dataclasses import HourlyForecastItem, DailyForecastItem, ChartData


def cache_key(prefix: str, value: str) -> str:
    """Build a cache key safe for cache backends."""
    import hashlib
    digest = hashlib.sha256(value.lower().encode('utf-8')).hexdigest()
    return f'weatherapp:{prefix}:{digest}'


def forecast_cache_value(latitude: Any, longitude: Any) -> str:
    """Return a stable cache coordinate key."""
    return f'{float(latitude):.4f},{float(longitude):.4f}'


def fetch_forecast(latitude: float, longitude: float) -> Dict[str, Any]:
    """Fetch and cache OpenWeatherMap forecast data."""
    c_key = cache_key('forecast', forecast_cache_value(latitude, longitude))
    cached_forecast = cache.get(c_key)
    if cached_forecast:
        return cached_forecast

    data = fetch_forecast_raw(latitude, longitude)
    cache.set(c_key, data, settings.CACHE_TIMEOUT_SECONDS)
    return data


def format_hourly_forecast(forecast: Dict[str, Any], timezone_offset: int, unit: str) -> List[HourlyForecastItem]:
    """Return the next eight forecast periods for the hourly rail."""
    hourly = []
    for item in forecast.get('list', [])[:8]:
        weather_item = (item.get('weather') or [{}])[0]
        icon = weather_item.get('icon') or '01d'
        description = str(weather_item.get('description') or 'N/A').title()
        hourly.append(
            HourlyForecastItem(
                time=format_local_time(item.get('dt'), timezone_offset),
                temperature=convert_temperature(item.get('main', {}).get('temp', 0), unit),
                temperature_unit=unit_labels(unit)['temperature'],
                icon_url=f'https://openweathermap.org/img/wn/{icon}@2x.png',
                description=description,
                rain_probability=int(round(float(item.get('pop') or 0) * 100)),
                animated_icon_class=animated_icon_class(icon, description),
            )
        )
    return hourly


def format_daily_forecast(forecast: Dict[str, Any], timezone_offset: int, unit: str) -> List[DailyForecastItem]:
    """Group the 3-hour forecast into five daily summaries."""
    days: Dict[str, Dict[str, Any]] = {}
    for item in forecast.get('list', []):
        date_key = format_local_time(item.get('dt'), timezone_offset, '%Y-%m-%d')
        day = days.setdefault(
            date_key,
            {
                'date': date_key,
                'label': format_local_time(item.get('dt'), timezone_offset, '%a'),
                'temps': [],
                'humidity': [],
                'rain_probability': 0,
                'description': '',
                'icon': '01d',
            },
        )
        main = item.get('main') or {}
        weather_item = (item.get('weather') or [{}])[0]
        day['temps'].append(float(main.get('temp', 0)))
        if main.get('humidity') is not None:
            day['humidity'].append(float(main['humidity']))
        day['rain_probability'] = max(day['rain_probability'], int(round(float(item.get('pop') or 0) * 100)))
        if not day['description']:
            day['description'] = str(weather_item.get('description') or 'N/A').title()
            day['icon'] = weather_item.get('icon') or '01d'

    daily = []
    for day in list(days.values())[:5]:
        temps = day['temps'] or [0]
        humidity_values = day['humidity'] or [0]
        daily.append(
            DailyForecastItem(
                label=day['label'],
                date=day['date'],
                high=convert_temperature(max(temps), unit),
                low=convert_temperature(min(temps), unit),
                temperature_unit=unit_labels(unit)['temperature'],
                humidity=int(round(sum(humidity_values) / len(humidity_values))),
                rain_probability=day['rain_probability'],
                description=day['description'],
                icon_url=f"https://openweathermap.org/img/wn/{day['icon']}@2x.png",
            )
        )
    return daily


def build_charts(hourly_forecast: List[HourlyForecastItem], daily_forecast: List[DailyForecastItem]) -> ChartData:
    """Prepare compact chart data for Chart.js canvas rendering."""
    return ChartData(
        hourly_labels=[item.time for item in hourly_forecast],
        hourly_temperatures=[item.temperature for item in hourly_forecast],
        hourly_rain=[item.rain_probability for item in hourly_forecast],
        daily_labels=[item.label for item in daily_forecast],
        daily_highs=[item.high for item in daily_forecast],
        daily_lows=[item.low for item in daily_forecast],
    )
