import re
from typing import Any, Dict, Optional
from .exceptions import CityValidationError
from .logger import logger

CITY_INPUT_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 .'-]*$")
COUNTRY_CODE_PATTERN = re.compile(r'^[A-Za-z]{2,3}$')
PRESERVED_CITY_ABBREVIATIONS = {'LA', 'NYC', 'DC'}
VALID_UNITS = {'metric', 'imperial'}


def normalize_city_name(city_part: str) -> str:
    """Normalize city words without changing known city abbreviations."""
    def normalize_word(match: re.Match[str]) -> str:
        word = match.group(0)
        if word.upper() in PRESERVED_CITY_ABBREVIATIONS and word.isupper():
            return word
        return word.lower().capitalize()

    return re.sub(r'[A-Za-z]+', normalize_word, city_part)


def normalize_city(raw_city: Optional[str]) -> str:
    """Trim and normalize city input while preserving optional country codes."""
    city_text = re.sub(r'\s+', ' ', (raw_city or '').strip())
    if not city_text:
        logger.info('Invalid city search rejected: empty input')
        raise CityValidationError('Please enter a city name.')

    city_part, separator, country_part = city_text.partition(',')
    city_part = city_part.strip()
    if not city_part:
        logger.info('Invalid city search rejected: missing city name')
        raise CityValidationError('Please enter a city name.')

    if not re.search(r'[A-Za-z]', city_part) or not CITY_INPUT_PATTERN.fullmatch(city_part):
        logger.info('Invalid city search rejected: invalid city input')
        raise CityValidationError('Please enter a valid city name.')

    normalized_city = normalize_city_name(city_part)
    normalized_country = country_part.strip()

    if separator and not normalized_country:
        logger.info('Invalid city search rejected: missing country code')
        raise CityValidationError('Please use City or City,COUNTRY format.')

    if normalized_country and not COUNTRY_CODE_PATTERN.fullmatch(normalized_country):
        logger.info('Invalid city search rejected: invalid country code')
        raise CityValidationError('Please use a valid country code.')

    if separator and normalized_country:
        return f'{normalized_city},{normalized_country.upper()}'

    return normalized_city


def normalize_unit(unit: Optional[str]) -> str:
    """Return a supported display unit."""
    return unit if unit in VALID_UNITS else 'metric'


def display_city_name(city_query: str) -> str:
    """Return the city portion of a normalized OpenWeatherMap query."""
    return city_query.split(',', 1)[0].strip()


def convert_temperature(celsius: Any, unit: str) -> Any:
    """Convert Celsius to the requested display unit."""
    if celsius == 'N/A':
        return celsius

    value = float(celsius)
    if unit == 'imperial':
        value = value * 9 / 5 + 32
    return round(value, 1)


def convert_wind_speed(meters_per_second: Any, unit: str) -> Any:
    """Convert wind speed from m/s to the requested display unit."""
    if meters_per_second == 'N/A':
        return meters_per_second

    value = float(meters_per_second)
    if unit == 'imperial':
        value = value * 2.23694
    return round(value, 1)


def unit_labels(unit: str) -> Dict[str, str]:
    """Return template labels for the selected display unit."""
    if unit == 'imperial':
        return {'temperature': 'F', 'wind': 'mph'}
    return {'temperature': 'C', 'wind': 'm/s'}


def animated_icon_class(icon_code: str, description: str) -> str:
    """Map weather condition text to a CSS animated icon class."""
    text = f'{icon_code} {description}'.lower()
    if 'thunder' in text or 'storm' in text:
        return 'weather-anim storm'
    if 'snow' in text:
        return 'weather-anim snow'
    if 'rain' in text or 'drizzle' in text:
        return 'weather-anim rain'
    if 'cloud' in text:
        return 'weather-anim cloud'
    if 'mist' in text or 'fog' in text or 'haze' in text:
        return 'weather-anim mist'
    return 'weather-anim sun'
