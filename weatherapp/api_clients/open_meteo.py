import requests
from typing import Any, Dict
from ..config import settings
from ..logger import logger


def fetch_open_meteo_raw(lat: float, lon: float) -> Dict[str, Any]:
    params = {
        'latitude': lat,
        'longitude': lon,
        'hourly': 'uv_index,precipitation_probability',
        'forecast_days': 2,
        'timezone': 'auto',
    }

    try:
        response = requests.get(settings.OPEN_METEO_URL, params=params, timeout=settings.REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as exc:
        logger.warning('Open-Meteo request failed lat=%s lon=%s error=%s', lat, lon, exc)
        return {}
