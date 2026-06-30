import math
from typing import Any, Dict, Optional, Tuple
from django.core.cache import cache

from ..config import settings
from ..api_clients.openweather import (
    fetch_current_weather_raw,
    fetch_current_weather_by_coords_raw,
    fetch_map_tile_raw,
)
from ..exceptions import WeatherAPIError
from ..utils import (
    animated_icon_class,
    convert_temperature,
    convert_wind_speed,
    display_city_name,
    unit_labels,
    normalize_unit,
)
from .timezone_service import format_local_time
from .dataclasses import WeatherData, MapData, MapLayer


def cache_key(prefix: str, value: str) -> str:
    """Build a cache key safe for cache backends."""
    import hashlib
    digest = hashlib.sha256(value.lower().encode('utf-8')).hexdigest()
    return f'weatherapp:{prefix}:{digest}'


def format_current_weather(data: Dict[str, Any], requested_city: str) -> WeatherData:
    """Convert current weather payload into template-ready WeatherData dataclass."""
    timezone_offset = int(data.get('timezone') or 0)
    weather_item = data['weather'][0]
    main = data['main']
    wind = data.get('wind') or {}
    sys = data.get('sys') or {}
    coord = data.get('coord') or {}
    visibility_meters = data.get('visibility')
    description = str(weather_item.get('description') or 'N/A').title()
    icon = weather_item.get('icon') or '01d'

    import datetime
    formatted_date = datetime.date.today().strftime('%B %d, %Y')

    return WeatherData(
        city=data.get('name') or display_city_name(requested_city),
        query=requested_city,
        country=sys.get('country') or 'N/A',
        description=description,
        icon=icon,
        icon_url=f'https://openweathermap.org/img/wn/{icon}@2x.png',
        animated_icon_class=animated_icon_class(icon, description),
        temperature_c=round(float(main['temp']), 1),
        feels_like_c=round(float(main.get('feels_like', main['temp'])), 1),
        humidity=main.get('humidity', 'N/A'),
        pressure=main.get('pressure', 'N/A'),
        wind_speed_ms=round(float(wind.get('speed', 0)), 1),
        visibility=round(float(visibility_meters) / 1000, 1) if visibility_meters is not None else 'N/A',
        sunrise=format_local_time(sys.get('sunrise'), timezone_offset),
        sunset=format_local_time(sys.get('sunset'), timezone_offset),
        latitude=coord.get('lat', 'N/A'),
        longitude=coord.get('lon', 'N/A'),
        timezone_offset=timezone_offset,
        date=formatted_date,
    )


def apply_units_to_weather(weather: WeatherData, unit: str) -> WeatherData:
    """Add display-unit fields to current weather data without mutating cached instance."""
    import copy
    labels = unit_labels(unit)
    weather_copy = copy.copy(weather)
    weather_copy.temperature = convert_temperature(weather.temperature_c, unit)
    weather_copy.feels_like = convert_temperature(weather.feels_like_c, unit)
    weather_copy.wind_speed = convert_wind_speed(weather.wind_speed_ms, unit)
    weather_copy.temperature_unit = labels['temperature']
    weather_copy.wind_unit = labels['wind']
    return weather_copy


def fetch_current_weather(
    city_query: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> WeatherData:
    """Fetch and cache current weather by city or coordinates."""
    if latitude is not None and longitude is not None:
        c_key = cache_key('current-coords', f'{latitude:.4f},{longitude:.4f}')
        requested_city = f'{latitude:.4f},{longitude:.4f}'
        
        cached_weather = cache.get(c_key)
        if cached_weather:
            return cached_weather
            
        data = fetch_current_weather_by_coords_raw(latitude, longitude)
    else:
        city_query = city_query or settings.DEFAULT_CITY
        c_key = cache_key('current-city', city_query)
        requested_city = city_query
        
        cached_weather = cache.get(c_key)
        if cached_weather:
            return cached_weather
            
        data = fetch_current_weather_raw(city_query)

    weather = format_current_weather(data, requested_city)
    cache.set(c_key, weather, settings.CACHE_TIMEOUT_SECONDS)
    return weather


def fetch_weather(city_query: str) -> WeatherData:
    """Compatibility alias for views/tests."""
    return fetch_current_weather(city_query=city_query)


def tile_coordinates(latitude: float, longitude: float, zoom: int = 5) -> Dict[str, int]:
    """Convert latitude and longitude to XYZ map tile coordinates."""
    lat_rad = math.radians(latitude)
    n = 2 ** zoom
    x = int((longitude + 180.0) / 360.0 * n)
    y = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
    return {'z': zoom, 'x': x, 'y': y}


def build_map_layers(latitude: float, longitude: float) -> MapData:
    """Prepare weather-map tile metadata."""
    tile = tile_coordinates(latitude, longitude)
    layers = [
        MapLayer(key=key, label=label, z=tile['z'], x=tile['x'], y=tile['y'])
        for key, label in settings.MAP_LAYERS.items()
    ]
    return MapData(
        latitude=round(latitude, 4),
        longitude=round(longitude, 4),
        zoom=tile['z'],
        x=tile['x'],
        y=tile['y'],
        layers=layers,
    )


def fetch_map_tile(layer: str, z: int, x: int, y: int) -> Tuple[bytes, str]:
    """Proxy map tile, caching responses locally."""
    c_key = cache_key('tile', f'{layer}:{z}:{x}:{y}')
    cached_tile = cache.get(c_key)
    if cached_tile:
        return cached_tile

    tile = fetch_map_tile_raw(layer, z, x, y)
    cache.set(c_key, tile, settings.CACHE_TIMEOUT_SECONDS)
    return tile
