import re
from typing import Any, Dict, Iterable, List, Optional
from django.core.cache import cache

from ..config import settings
from ..api_clients.pixabay import fetch_pixabay_raw
from ..logger import logger


def cache_key(prefix: str, value: str) -> str:
    """Build a cache key safe for cache backends."""
    import hashlib
    digest = hashlib.sha256(value.lower().encode('utf-8')).hexdigest()
    return f'weatherapp:{prefix}:{digest}'


def city_search_terms(city_name: str) -> Iterable[str]:
    """Return Pixabay search terms in strict preferred fallback order."""
    return (
        f'{city_name} landmark',
        f'{city_name} downtown',
        f'{city_name} skyline',
        f'{city_name} aerial',
        city_name,
    )


def city_tokens(city_name: str) -> List[str]:
    """Return significant lowercase tokens used to reject unrelated image hits."""
    return [token for token in re.split(r'[^a-z0-9]+', city_name.lower()) if token]


def image_metadata_text(image: Dict[str, Any]) -> str:
    """Return searchable Pixabay metadata for relevance checks."""
    return ' '.join(
        str(image.get(field, ''))
        for field in ('tags', 'pageURL', 'largeImageURL', 'webformatURL', 'previewURL')
    ).lower()


def image_matches_city(image: Dict[str, Any], tokens: List[str]) -> bool:
    """Accept only Pixabay hits whose metadata includes all requested city tokens."""
    searchable_text = image_metadata_text(image)
    return all(token in searchable_text for token in tokens)


def image_resolution(image: Dict[str, Any]) -> int:
    """Return total image pixels for quality comparison."""
    return int(image.get('imageWidth') or 0) * int(image.get('imageHeight') or 0)


def image_identifier(image: Dict[str, Any]) -> str:
    """Return a stable identifier used to ignore duplicate Pixabay images."""
    return str(
        image.get('id')
        or image.get('largeImageURL')
        or image.get('webformatURL')
        or image.get('pageURL')
        or ''
    )


def image_tags(image: Dict[str, Any]) -> List[str]:
    """Return normalized Pixabay tag tokens."""
    return [tag.strip().lower() for tag in str(image.get('tags', '')).split(',') if tag.strip()]


def image_tag_tokens(image: Dict[str, Any]) -> List[str]:
    """Return normalized word tokens from Pixabay tags."""
    return city_tokens(str(image.get('tags', '')))


def is_likely_blurry_image(image: Dict[str, Any]) -> bool:
    """Reject low-resolution, tiny, or intentionally blurred/abstract images."""
    width = int(image.get('imageWidth') or 0)
    height = int(image.get('imageHeight') or 0)
    if width < settings.MIN_CITY_IMAGE_WIDTH or height < settings.MIN_CITY_IMAGE_HEIGHT:
        return True

    tags = set(image_tags(image)) | set(image_tag_tokens(image))
    return bool(tags & settings.BLURRY_IMAGE_TAGS)


def pixabay_relevance_score(image: Dict[str, Any], city_name: str, search_term: str, query_order: int) -> int:
    """Score image relevance using city-token matches, query intent, and Pixabay signals."""
    metadata = image_metadata_text(image)
    tokens = city_tokens(city_name)
    if not tokens or not all(token in metadata for token in tokens):
        return 0

    score = 3 * len(tokens)
    city_phrase = city_name.lower()
    if city_phrase in metadata:
        score += 3

    query_keyword = search_term.replace(city_name, '', 1).strip().lower()
    query_priority = max(0, len(tuple(city_search_terms(city_name))) - query_order)
    score += query_priority

    if query_keyword and query_keyword in metadata:
        score += 4

    tags = set(image_tags(image))
    for keyword in ('landmark', 'downtown', 'skyline', 'aerial', 'city'):
        if keyword in tags or keyword in metadata:
            score += 1

    score += min(int(image.get('likes') or 0) // 100, 3)
    score += min(int(image.get('downloads') or 0) // 1000, 3)
    score += min(int(image.get('views') or 0) // 5000, 3)
    return score


def best_ranked_image(candidates: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Choose the highest-resolution image from sufficiently relevant candidates."""
    if not candidates:
        return None

    return max(
        candidates,
        key=lambda candidate: (image_resolution(candidate['image']), int(candidate['relevance_score'])),
    )['image']


def get_best_city_image(city_name: str) -> str:
    """Return the best relevant Pixabay city image or a professional default."""
    c_key = cache_key('background', city_name)
    cached_image_url = cache.get(c_key)
    if cached_image_url:
        return cached_image_url

    pixabay_api_key = settings.pixabay_api_key
    if not pixabay_api_key:
        logger.info('Pixabay API key is missing; using default background')
        return settings.DEFAULT_IMAGE_URL

    tokens = city_tokens(city_name)
    if not tokens:
        return settings.DEFAULT_IMAGE_URL

    seen_images = set()
    candidates: List[Dict[str, Any]] = []
    search_terms = tuple(city_search_terms(city_name))

    for query_order, search_term in enumerate(search_terms):
        hits_data = fetch_pixabay_raw(search_term)
        hits = hits_data.get('hits') or []

        for image in hits:
            identifier = image_identifier(image)
            if not identifier or identifier in seen_images:
                continue

            seen_images.add(identifier)
            if is_likely_blurry_image(image) or not image_matches_city(image, tokens):
                continue

            relevance_score = pixabay_relevance_score(image, city_name, search_term, query_order)
            if relevance_score < settings.MIN_CITY_IMAGE_RELEVANCE:
                continue

            candidates.append({'image': image, 'relevance_score': relevance_score})

    selected_image = best_ranked_image(candidates)
    if selected_image:
        image_url = selected_image.get('largeImageURL') or selected_image.get('webformatURL')
        if image_url:
            cache.set(c_key, image_url, settings.CACHE_TIMEOUT_SECONDS)
            return image_url

    logger.info('No relevant Pixabay background found for city=%s; using default background', city_name)
    cache.set(c_key, settings.DEFAULT_IMAGE_URL, settings.CACHE_TIMEOUT_SECONDS)
    return settings.DEFAULT_IMAGE_URL


def get_city_image_url(city_name: str) -> str:
    """Compatibility wrapper for the city background selector."""
    return get_best_city_image(city_name)
