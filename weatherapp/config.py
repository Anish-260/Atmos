import os
from pathlib import Path
from typing import Set, Dict

BASE_DIR = Path(__file__).resolve().parent.parent

def load_env_file() -> None:
    """Load local .env values without logging or exposing secrets."""
    env_path = BASE_DIR / '.env'
    if not env_path.exists():
        return

    with env_path.open() as env_file:
        for line in env_file:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue

            key, value = line.split('=', 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if not os.environ.get(key):
                os.environ[key] = value

load_env_file()


class Settings:
    BASE_DIR: Path = BASE_DIR
    DEFAULT_CITY: str = 'Kolkata'
    DEFAULT_IMAGE_URL: str = 'https://images.pexels.com/photos/3008509/pexels-photo-3008509.jpeg?auto=compress&cs=tinysrgb&w=1600'
    
    OPENWEATHERMAP_URL: str = 'https://api.openweathermap.org/data/2.5/weather'
    OPENWEATHERMAP_FORECAST_URL: str = 'https://api.openweathermap.org/data/2.5/forecast'
    OPENWEATHERMAP_AIR_URL: str = 'https://api.openweathermap.org/data/2.5/air_pollution'
    OPENWEATHERMAP_TILE_URL: str = 'https://tile.openweathermap.org/map/{layer}/{z}/{x}/{y}.png'
    OPENWEATHERMAP_GEO_URL: str = 'https://api.openweathermap.org/geo/1.0/direct'
    OPEN_METEO_URL: str = 'https://api.open-meteo.com/v1/forecast'
    PIXABAY_URL: str = 'https://pixabay.com/api/'
    
    REQUEST_TIMEOUT_SECONDS: int = 5
    CACHE_TIMEOUT_SECONDS: int = 10 * 60
    
    MIN_CITY_IMAGE_RELEVANCE: int = 4
    MIN_CITY_IMAGE_WIDTH: int = 1280
    MIN_CITY_IMAGE_HEIGHT: int = 720
    BLURRY_IMAGE_TAGS: Set[str] = {'blur', 'blurred', 'blurry', 'bokeh', 'defocused', 'abstract', 'background'}
    
    MAP_LAYERS: Dict[str, str] = {
        'clouds_new': 'Clouds',
        'precipitation_new': 'Precipitation',
        'pressure_new': 'Pressure',
        'temp_new': 'Temperature',
        'wind_new': 'Wind',
    }

    @property
    def openweathermap_api_key(self) -> str:
        return os.getenv('OPENWEATHERMAP_API_KEY', '')

    @property
    def pixabay_api_key(self) -> str:
        return os.getenv('PIXABAY_API_KEY', '')

settings = Settings()
