from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.urls import reverse

from . import preferences
from .config import settings
settings.MAP_LAYERS['pressure_new'] = 'Pressure'
from .exceptions import CityValidationError, WeatherAPIError
from .utils import normalize_city, normalize_unit, unit_labels
from .services.dashboard_service import build_weather_dashboard
from .services.weather_service import fetch_map_tile

DEFAULT_CITY = settings.DEFAULT_CITY
DEFAULT_IMAGE_URL = settings.DEFAULT_IMAGE_URL


def parse_coordinates(request) -> Optional[Tuple[float, float]]:
    """Return browser geolocation coordinates from a POST request."""
    try:
        latitude = float(request.POST.get('latitude', ''))
        longitude = float(request.POST.get('longitude', ''))
    except (TypeError, ValueError):
        return None

    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        return None

    return latitude, longitude


def map_tile_urls(map_data: Dict[str, Any]) -> Dict[str, Any]:
    """Attach Django tile-proxy URLs to map layer metadata."""
    enriched = dict(map_data)
    enriched['layers'] = [
        {
            **layer,
            'tile_url': reverse(
                'weather_map_tile',
                kwargs={'layer': layer['key'], 'z': layer['z'], 'x': layer['x'], 'y': layer['y']},
            ),
        }
        for layer in map_data.get('layers', [])
    ]
    return enriched


def base_context(request, unit: str, error_message: str = '') -> Dict[str, Any]:
    """Build context shared by success and error states."""
    recent = preferences.session_list(request.session, preferences.RECENT_KEY)
    favorites = preferences.session_list(request.session, preferences.FAVORITES_KEY)
    return {
        'error_message': error_message,
        'image_url': DEFAULT_IMAGE_URL,
        'city_input': '',
        'weather': None,
        'hourly_forecast': [],
        'daily_forecast': [],
        'air_quality': {},
        'environmental': {},
        'charts': {},
        'map': {},
        'recent_searches': recent,
        'favorite_cities': favorites,
        'is_favorite': False,
        'unit': unit,
        'unit_labels': unit_labels(unit),
        'unit_options': [
            {'value': 'metric', 'label': 'C'},
            {'value': 'imperial', 'label': 'F'},
        ],
        'show_alert': False,
        'alert_message': '',
    }


def success_context(request, dashboard: Dict[str, Any], city_query: str, unit: str) -> Dict[str, Any]:
    """Build the template context for a complete weather dashboard."""
    preferences.remember_city(request.session, city_query)
    preferences.add_recent_search(request.session, city_query)

    context = base_context(request, unit)
    context.update(dashboard)
    context['city_input'] = city_query
    context['map'] = map_tile_urls(dashboard.get('map', {}))
    context['is_favorite'] = preferences.is_favorite(request.session, city_query)
    context['recent_searches'] = preferences.session_list(request.session, preferences.RECENT_KEY)
    context['favorite_cities'] = preferences.session_list(request.session, preferences.FAVORITES_KEY)
    return context


def resolve_dashboard(request, unit: str) -> Dict[str, Any]:
    """Resolve the requested action and build a dashboard or validation error."""
    action = request.POST.get('action') or request.GET.get('action') or 'load'

    if action == 'geolocation':
        try:
            latitude = float(request.POST.get('latitude') or request.GET.get('latitude') or '')
            longitude = float(request.POST.get('longitude') or request.GET.get('longitude') or '')
        except (TypeError, ValueError):
            return base_context(request, unit, 'Location unavailable. Please search by city name.')

        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            return base_context(request, unit, 'Location unavailable. Please search by city name.')

        dashboard = build_weather_dashboard(unit=unit, latitude=latitude, longitude=longitude)
        city_query = dashboard['weather']['query']
        return success_context(request, dashboard, city_query, unit)

    raw_city = ''
    if request.method == 'POST':
        raw_city = request.POST.get('city') or request.POST.get('selected_city') or ''
    else:
        raw_city = request.GET.get('city') or preferences.last_city(request.session, DEFAULT_CITY)

    try:
        city_query = normalize_city(raw_city)
    except CityValidationError as exc:
        return base_context(request, unit, str(exc))

    if request.method == 'POST' and action == 'toggle_favorite':
        preferences.toggle_favorite(request.session, city_query)

    dashboard = build_weather_dashboard(unit=unit, city_query=city_query)
    return success_context(request, dashboard, city_query, unit)


def serialize_context(context: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure context dictionary is fully JSON serializable."""
    serialized = {}
    for k, v in context.items():
        if k == 'weather' and v is not None:
            serialized_weather = dict(v)
            if 'date' in serialized_weather and not isinstance(serialized_weather['date'], str):
                serialized_weather['date'] = serialized_weather['date'].strftime('%B %d, %Y')
            serialized[k] = serialized_weather
        else:
            serialized[k] = v
    return serialized


def home(request):
    """Render the portfolio weather dashboard."""
    unit = normalize_unit(request.GET.get('unit') or request.POST.get('unit') or preferences.selected_unit(request.session))
    preferences.set_unit(request.session, unit)

    try:
        context = resolve_dashboard(request, unit)
    except WeatherAPIError as exc:
        context = base_context(request, unit, str(exc))

    if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.GET.get('format') == 'json':
        from django.http import JsonResponse
        return JsonResponse(serialize_context(context))

    return render(request, 'weatherapp/index.html', context)


def map_tile(request, layer: str, z: int, x: int, y: int):
    """Proxy OpenWeatherMap weather tiles without exposing the API key in HTML."""
    try:
        content, content_type = fetch_map_tile(layer, z, x, y)
    except WeatherAPIError as exc:
        raise Http404(str(exc))
    return HttpResponse(content, content_type=content_type)


def offline(request):
    """Render the PWA offline fallback page."""
    return render(request, 'weatherapp/offline.html')


def service_worker(request):
    """Serve the service worker at the site root for PWA scope."""
    service_worker_path = Path(__file__).resolve().parent.parent / 'static' / 'service-worker.js'
    content = service_worker_path.read_text()
    return HttpResponse(content, content_type='application/javascript')


def error_404(request, exception=None):
    """Render a friendly not-found page."""
    return render(request, 'weatherapp/404.html', status=404)


def error_500(request):
    """Render a friendly server-error page."""
    return render(request, 'weatherapp/500.html', status=500)
