from dataclasses import dataclass
from typing import List, Dict, Any, Optional

@dataclass
class WeatherData:
    city: str
    query: str
    country: str
    description: str
    icon: str
    icon_url: str
    animated_icon_class: str
    temperature_c: float
    feels_like_c: float
    humidity: Any
    pressure: Any
    wind_speed_ms: float
    visibility: Any
    sunrise: str
    sunset: str
    latitude: Any
    longitude: Any
    timezone_offset: int
    date: str
    temperature: Optional[float] = None
    feels_like: Optional[float] = None
    wind_speed: Optional[float] = None
    temperature_unit: Optional[str] = None
    wind_unit: Optional[str] = None


@dataclass
class HourlyForecastItem:
    time: str
    temperature: float
    temperature_unit: str
    icon_url: str
    description: str
    rain_probability: int
    animated_icon_class: str


@dataclass
class DailyForecastItem:
    label: str
    date: str
    high: float
    low: float
    temperature_unit: str
    humidity: int
    rain_probability: int
    description: str
    icon_url: str


@dataclass
class AirQualityData:
    aqi: Any
    label: str
    advice: str
    pm25: Any
    pm10: Any


@dataclass
class EnvironmentalData:
    uv_index: Any
    uv_label: str
    rain_probability: int


@dataclass
class ChartData:
    hourly_labels: List[str]
    hourly_temperatures: List[float]
    hourly_rain: List[int]
    daily_labels: List[str]
    daily_highs: List[float]
    daily_lows: List[float]


@dataclass
class MapLayer:
    key: str
    label: str
    z: int
    x: int
    y: int
    tile_url: Optional[str] = None


@dataclass
class MapData:
    latitude: float
    longitude: float
    zoom: int
    x: int
    y: int
    layers: List[MapLayer]
