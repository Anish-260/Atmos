from typing import Any, Dict
from django.core.cache import cache

from ..config import settings
from ..api_clients.openweather import fetch_air_quality_raw
from ..exceptions import WeatherAPIError
from ..logger import logger
from .dataclasses import AirQualityData


def cache_key(prefix: str, value: str) -> str:
    """Build a cache key safe for cache backends."""
    import hashlib
    digest = hashlib.sha256(value.lower().encode('utf-8')).hexdigest()
    return f'weatherapp:{prefix}:{digest}'


def forecast_cache_value(latitude: Any, longitude: Any) -> str:
    """Return a stable cache coordinate key."""
    return f'{float(latitude):.4f},{float(longitude):.4f}'


def fetch_air_quality(latitude: float, longitude: float) -> Dict[str, Any]:
    """Fetch and cache Air Quality Index data."""
    c_key = cache_key('air', forecast_cache_value(latitude, longitude))
    cached_air = cache.get(c_key)
    if cached_air:
        return cached_air

    data = fetch_air_quality_raw(latitude, longitude)
    cache.set(c_key, data, settings.CACHE_TIMEOUT_SECONDS)
    return data


def format_air_quality(data: Dict[str, Any]) -> AirQualityData:
    """Format OpenWeatherMap air quality data into AirQualityData dataclass."""
    item = (data.get('list') or [{}])[0]
    aqi = int((item.get('main') or {}).get('aqi') or 0)
    labels = {
        1: ('Good', 'Low health risk'),
        2: ('Fair', 'Acceptable air quality'),
        3: ('Moderate', 'Sensitive groups take care'),
        4: ('Poor', 'Limit prolonged outdoor exertion'),
        5: ('Very Poor', 'Avoid outdoor exertion if possible'),
    }
    label, advice = labels.get(aqi, ('Unavailable', 'AQI data is unavailable'))
    components = item.get('components') or {}
    return AirQualityData(
        aqi=aqi or 'N/A',
        label=label,
        advice=advice,
        pm25=components.get('pm2_5', 'N/A'),
        pm10=components.get('pm10', 'N/A'),
    )


def safe_air_quality(latitude: float, longitude: float) -> AirQualityData:
    """Return air quality data without failing the whole dashboard."""
    try:
        return format_air_quality(fetch_air_quality(latitude, longitude))
    except WeatherAPIError as exc:
        logger.warning('Air quality unavailable lat=%s lon=%s error=%s', latitude, longitude, exc)
        return AirQualityData(
            aqi='N/A',
            label='Unavailable',
            advice='Air quality data is unavailable',
            pm25='N/A',
            pm10='N/A',
        )
