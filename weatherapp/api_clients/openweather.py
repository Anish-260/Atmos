import requests
from typing import Any, Dict, Tuple
from ..config import settings
from ..exceptions import (
    WeatherAPIError,
    CityNotFoundError,
    RateLimitExceededError,
    AuthenticationError,
)
from ..logger import logger


def weather_exception_by_status(status_code: int, message: str) -> WeatherAPIError:
    if status_code == 401:
        return AuthenticationError("Invalid API key.")
    if status_code == 404:
        return CityNotFoundError("City not found.")
    if status_code == 429:
        return RateLimitExceededError("API limit exceeded.")
    return WeatherAPIError(message or "Weather service unavailable.")


def request_json(url: str, params: Dict[str, Any], service_name: str) -> Dict[str, Any]:
    try:
        response = requests.get(url, params=params, timeout=settings.REQUEST_TIMEOUT_SECONDS)
    except requests.Timeout as exc:
        logger.warning('%s request timed out', service_name)
        raise WeatherAPIError('Request timed out.') from exc
    except requests.ConnectionError as exc:
        logger.warning('%s network error', service_name)
        raise WeatherAPIError('Check your internet connection.') from exc
    except requests.RequestException as exc:
        logger.exception('%s request failed', service_name)
        raise WeatherAPIError('Weather service unavailable.') from exc

    try:
        data = response.json()
    except ValueError as exc:
        logger.exception('%s returned invalid JSON status=%s', service_name, response.status_code)
        raise WeatherAPIError('Weather service unavailable.') from exc

    if response.status_code != 200:
        logger.warning(
            '%s API failure status=%s message=%s',
            service_name,
            response.status_code,
            data.get('message', 'No API message'),
        )
        raise weather_exception_by_status(response.status_code, data.get('message', ''))

    return data


def api_key() -> str:
    key = settings.openweathermap_api_key
    if not key:
        logger.error('OpenWeatherMap API key is missing')
        raise AuthenticationError('Invalid API key.')
    return key


def fetch_current_weather_raw(city: str) -> Dict[str, Any]:
    params = {'q': city, 'appid': api_key(), 'units': 'metric'}
    return request_json(settings.OPENWEATHERMAP_URL, params, 'OpenWeatherMap current weather')


def fetch_current_weather_by_coords_raw(lat: float, lon: float) -> Dict[str, Any]:
    params = {'lat': lat, 'lon': lon, 'appid': api_key(), 'units': 'metric'}
    return request_json(settings.OPENWEATHERMAP_URL, params, 'OpenWeatherMap current weather')


def fetch_forecast_raw(lat: float, lon: float) -> Dict[str, Any]:
    params = {'lat': lat, 'lon': lon, 'appid': api_key(), 'units': 'metric'}
    return request_json(settings.OPENWEATHERMAP_FORECAST_URL, params, 'OpenWeatherMap forecast')


def fetch_air_quality_raw(lat: float, lon: float) -> Dict[str, Any]:
    params = {'lat': lat, 'lon': lon, 'appid': api_key()}
    return request_json(settings.OPENWEATHERMAP_AIR_URL, params, 'OpenWeatherMap air quality')


def fetch_map_tile_raw(layer: str, z: int, x: int, y: int) -> Tuple[bytes, str]:
    if layer not in settings.MAP_LAYERS:
        raise WeatherAPIError('Weather map layer is unavailable.')

    params = {'appid': api_key()}
    url = settings.OPENWEATHERMAP_TILE_URL.format(layer=layer, z=z, x=x, y=y)
    try:
        response = requests.get(url, params=params, timeout=settings.REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
    except requests.RequestException as exc:
        logger.warning('Weather map tile failed layer=%s z=%s x=%s y=%s error=%s', layer, z, x, y, exc)
        raise WeatherAPIError('Weather map is unavailable.') from exc

    content_type = response.headers.get('Content-Type', 'image/png')
    return response.content, content_type


def fetch_city_suggestions(query: str, limit: int = 8) -> list:
    """Fetch city suggestions matching a search query from Geocoding API."""
    params = {'q': query, 'limit': limit, 'appid': api_key()}
    url = getattr(settings, 'OPENWEATHERMAP_GEO_URL', 'https://api.openweathermap.org/geo/1.0/direct')
    return request_json(url, params, 'OpenWeatherMap geocoding autocomplete')
