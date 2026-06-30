from ..exceptions import CityValidationError, WeatherAPIError
from ..config import settings
from ..utils import (
    normalize_city,
    normalize_unit,
    display_city_name,
    unit_labels,
    convert_temperature,
    convert_wind_speed,
    animated_icon_class,
)
from .weather_service import (
    fetch_current_weather,
    fetch_weather,
    fetch_map_tile,
    build_map_layers,
    tile_coordinates,
    apply_units_to_weather,
    format_current_weather,
)
from .forecast_service import (
    fetch_forecast,
    format_hourly_forecast,
    format_daily_forecast,
    build_charts,
)
from .air_quality_service import (
    fetch_air_quality,
    format_air_quality,
    safe_air_quality,
)
from .image_service import (
    get_best_city_image,
    get_city_image_url,
)
from .dashboard_service import (
    build_weather_dashboard,
    format_environmental_data,
)

DEFAULT_CITY = settings.DEFAULT_CITY
DEFAULT_IMAGE_URL = settings.DEFAULT_IMAGE_URL
