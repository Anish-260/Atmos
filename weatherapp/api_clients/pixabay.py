import requests
from typing import Any, Dict
from ..config import settings
from ..logger import logger


def fetch_pixabay_raw(search_term: str) -> Dict[str, Any]:
    pixabay_api_key = settings.pixabay_api_key
    if not pixabay_api_key:
        logger.info('Pixabay API key is missing')
        return {}

    params = {
        'key': pixabay_api_key,
        'q': search_term,
        'image_type': 'photo',
        'orientation': 'horizontal',
        'category': 'places',
        'min_width': settings.MIN_CITY_IMAGE_WIDTH,
        'safesearch': 'true',
        'per_page': 50,
        'order': 'popular',
    }

    try:
        response = requests.get(settings.PIXABAY_URL, params=params, timeout=settings.REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as exc:
        logger.warning('Pixabay request failed for term=%s error=%s', search_term, exc)
        return {}
