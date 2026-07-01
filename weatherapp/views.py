from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.urls import reverse

from . import preferences
from .config import settings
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
    favourites = preferences.session_list(request.session, preferences.FAVOURITES_KEY)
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
        'favourite_cities': favourites,
        'is_favourite': False,
        'unit': unit,
        'unit_labels': unit_labels(unit),
        'unit_options': [
            {'value': 'metric', 'label': 'C'},
            {'value': 'imperial', 'label': 'F'},
        ],
        'show_alert': False,
        'alert_message': '',
        'alert_type': 'info',
    }


def success_context(request, dashboard: Dict[str, Any], city_query: str, unit: str) -> Dict[str, Any]:
    """Build the template context for a complete weather dashboard."""
    preferences.remember_city(request.session, city_query)
    preferences.add_recent_search(request.session, city_query)

    context = base_context(request, unit)
    context.update(dashboard)
    context['city_input'] = city_query
    context['map'] = map_tile_urls(dashboard.get('map', {}))
    context['is_favourite'] = preferences.is_favourite(request.session, city_query)
    context['recent_searches'] = preferences.session_list(request.session, preferences.RECENT_KEY)
    context['favourite_cities'] = preferences.session_list(request.session, preferences.FAVOURITES_KEY)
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

    show_alert = False
    alert_message = ''
    alert_type = 'info'

    if request.method == 'POST' and action == 'toggle_favourite':
        button_text = request.POST.get('button_text', '').strip()
        is_already_fav = preferences.is_favourite(request.session, city_query)

        if "Saved" in button_text or "Remove" in button_text:
            if is_already_fav:
                preferences.toggle_favourite(request.session, city_query)
            alert_message = f"Removed {city_query} from favourites."
            show_alert = True
            alert_type = 'info'
        elif "Save" in button_text:
            if is_already_fav:
                alert_message = "Already added to favourites."
                show_alert = True
                alert_type = 'info'
            else:
                preferences.toggle_favourite(request.session, city_query)
                alert_message = f"Added {city_query} to favourites."
                show_alert = True
                alert_type = 'success'
        else:
            is_added = preferences.toggle_favourite(request.session, city_query)
            if is_added:
                alert_message = f"Added {city_query} to favourites."
                alert_type = 'success'
            else:
                alert_message = f"Removed {city_query} from favourites."
                alert_type = 'info'
            show_alert = True

    dashboard = build_weather_dashboard(unit=unit, city_query=city_query)
    context = success_context(request, dashboard, city_query, unit)
    if show_alert:
        context['show_alert'] = True
        context['alert_message'] = alert_message
        context['alert_type'] = alert_type
    return context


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


COUNTRY_NAMES = {
    "AF": "Afghanistan", "AX": "Åland Islands", "AL": "Albania", "DZ": "Algeria", "AS": "American Samoa",
    "AD": "Andorra", "AO": "Angola", "AI": "Anguilla", "AQ": "Antarctica", "AG": "Antigua and Barbuda",
    "AR": "Argentina", "AM": "Armenia", "AW": "Aruba", "AU": "Australia", "AT": "Austria", "AZ": "Azerbaijan",
    "BS": "Bahamas", "BH": "Bahrain", "BD": "Bangladesh", "BB": "Barbados", "BY": "Belarus", "BE": "Belgium",
    "BZ": "Belize", "BJ": "Benin", "BM": "Bermuda", "BT": "Bhutan", "BO": "Bolivia", "BQ": "Bonaire",
    "BA": "Bosnia and Herzegovina", "BW": "Botswana", "BV": "Bouvet Island", "BR": "Brazil",
    "IO": "British Indian Ocean Territory", "BN": "Brunei", "BG": "Bulgaria", "BF": "Burkina Faso",
    "BI": "Burundi", "CV": "Cabo Verde", "KH": "Cambodia", "CM": "Cameroon", "CA": "Canada", "KY": "Cayman Islands",
    "CF": "Central African Republic", "TD": "Chad", "CL": "Chile", "CN": "China", "CX": "Christmas Island",
    "CC": "Cocos (Keeling) Islands", "CO": "Colombia", "KM": "Comoros", "CD": "Congo (DRC)", "CG": "Congo (Republic)",
    "CK": "Cook Islands", "CR": "Costa Rica", "CI": "Côte d'Ivoire", "HR": "Croatia", "CU": "Cuba", "CW": "Curaçao",
    "CY": "Cyprus", "CZ": "Czechia", "DK": "Denmark", "DJ": "Djibouti", "DM": "Dominica", "DO": "Dominican Republic",
    "EC": "Ecuador", "EG": "Egypt", "SV": "El Salvador", "GQ": "Equatorial Guinea", "ER": "Eritrea", "EE": "Estonia",
    "SZ": "Eswatini", "ET": "Ethiopia", "FK": "Falkland Islands", "FO": "Faroe Islands", "FJ": "Fiji", "FI": "Finland",
    "FR": "France", "GF": "French Guiana", "PF": "French Polynesia", "TF": "French Southern Territories",
    "GA": "Gabon", "GM": "Gambia", "GE": "Georgia", "DE": "Germany", "GH": "Ghana", "GI": "Gibraltar", "GR": "Greece",
    "GL": "Greenland", "GD": "Grenada", "GP": "Guadeloupe", "GU": "Guam", "GT": "Guatemala", "GG": "Guernsey",
    "GN": "Guinea", "GW": "Guinea-Bissau", "GY": "Guyana", "HT": "Haiti", "HM": "Heard Island and McDonald Islands",
    "VA": "Holy See", "HN": "Honduras", "HK": "Hong Kong", "HU": "Hungary", "IS": "Iceland", "IN": "India",
    "ID": "Indonesia", "IR": "Iran", "IQ": "Iraq", "IE": "Ireland", "IM": "Isle of Man", "IL": "Israel", "IT": "Italy",
    "JM": "Jamaica", "JP": "Japan", "JE": "Jersey", "JO": "Jordan", "KZ": "Kazakhstan", "KE": "Kenya", "KI": "Kiribati",
    "KP": "North Korea", "KR": "South Korea", "KW": "Kuwait", "KG": "Kyrgyzstan", "LA": "Laos", "LV": "Latvia",
    "LB": "Lebanon", "LS": "Lesotho", "LR": "Liberia", "LY": "Libya", "LI": "Liechtenstein", "LT": "Lithuania",
    "LU": "Luxembourg", "MO": "Macao", "MG": "Madagascar", "MW": "Malawi", "MY": "Malaysia", "MV": "Maldives",
    "ML": "Mali", "MT": "Malta", "MH": "Marshall Islands", "MQ": "Martinique", "MR": "Mauritania", "MU": "Mauritius",
    "YT": "Mayotte", "MX": "Mexico", "FM": "Micronesia", "MD": "Moldova", "MC": "Monaco", "MN": "Mongolia",
    "ME": "Montenegro", "MS": "Montserrat", "MA": "Morocco", "MZ": "Mozambique", "MM": "Myanmar", "NA": "Namibia",
    "NR": "Nauru", "NP": "Nepal", "NL": "Netherlands", "NC": "New Caledonia", "NZ": "New Zealand", "NI": "Nicaragua",
    "NE": "Niger", "NG": "Nigeria", "NU": "Niue", "NF": "Norfolk Island", "MP": "Northern Mariana Islands",
    "NO": "Norway", "OM": "Oman", "PK": "Pakistan", "PW": "Palau", "PS": "Palestine", "PA": "Panama",
    "PG": "Papua New Guinea", "PY": "Paraguay", "PE": "Peru", "PH": "Philippines", "PN": "Pitcairn", "PL": "Poland",
    "PT": "Portugal", "PR": "Puerto Rico", "QA": "Qatar", "RE": "Réunion", "RO": "Romania", "RU": "Russia",
    "RW": "Rwanda", "BL": "Saint Barthélemy", "SH": "Saint Helena", "KN": "Saint Kitts and Nevis", "LC": "Saint Lucia",
    "MF": "Saint Martin", "PM": "Saint Pierre and Miquelon", "VC": "Saint Vincent and the Grenadines",
    "WS": "Samoa", "SM": "San Marino", "ST": "São Tomé and Príncipe", "SA": "Saudi Arabia", "SN": "Senegal",
    "RS": "Serbia", "SC": "Seychelles", "SL": "Sierra Leone", "SG": "Singapore", "SX": "Sint Maarten",
    "SK": "Slovakia", "SI": "Slovenia", "SB": "Solomon Islands", "SO": "Somalia", "ZA": "South Africa",
    "GS": "South Georgia and the South Sandwich Islands", "SS": "South Sudan", "ES": "Spain", "LK": "Sri Lanka",
    "SD": "Sudan", "SR": "Suriname", "SJ": "Svalbard and Jan Mayen", "SE": "Sweden", "CH": "Switzerland",
    "SY": "Syria", "TW": "Taiwan", "TJ": "Tajikistan", "TZ": "Tanzania", "TH": "Thailand", "TL": "Timor-Leste",
    "TG": "Togo", "TK": "Tokelau", "TO": "Tonga", "TT": "Trinidad and Tobago", "TN": "Tunisia", "TR": "Türkiye",
    "TM": "Turkmenistan", "TC": "Turks and Caicos Islands", "TV": "Tuvalu", "UG": "Uganda", "UA": "Ukraine",
    "AE": "United Arab Emirates", "GB": "UK", "US": "USA", "UM": "US Minor Outlying Islands", "UY": "Uruguay",
    "UZ": "Uzbekistan", "VU": "Vanuatu", "VE": "Venezuela", "VN": "Vietnam", "VG": "British Virgin Islands",
    "VI": "US Virgin Islands", "WF": "Wallis and Futuna", "EH": "Western Sahara", "YE": "Yemen", "ZM": "Zambia",
    "ZW": "Zimbabwe"
}

from django.http import JsonResponse
from .api_clients import openweather
from .logger import logger
from .city_db import CITIES_DB

def autocomplete(request):
    """Geocoding API autocomplete endpoint supplemented by local database."""
    query = request.GET.get('q', '').strip()
    if len(query) < 1:
        return JsonResponse([], safe=False)

    # 0. Handle 1-character query purely locally to avoid heavy API load
    if len(query) == 1:
        query_lower = query.lower()
        local_matches = []
        for city in CITIES_DB:
            if query_lower in city['name'].lower():
                local_matches.append(city)

        # Sort: prefix match first, then pop desc
        def get_sort_key(c):
            name_lower = c['name'].lower()
            starts_with = 0 if name_lower.startswith(query_lower) else 1
            return (starts_with, -c['pop'], c['name'])

        local_matches.sort(key=get_sort_key)

        suggestions = []
        for item in local_matches[:8]:
            city_name = item['name']
            country_code = item['country']
            state = item['state']
            country_name = COUNTRY_NAMES.get(country_code.upper(), country_code)

            if state:
                region = f"{state}, {country_name}"
            else:
                region = country_name

            search_name = f"{city_name},{country_code.upper()}"
            suggestions.append({
                'city': city_name,
                'state': state,
                'country_code': country_code,
                'country_name': country_name,
                'region': region,
                'search_name': search_name,
            })
        return JsonResponse(suggestions, safe=False)

    api_failed = False
    api_network_error = False
    suggestions = []

    # 1. Attempt API query first
    try:
        results = openweather.fetch_city_suggestions(query, limit=8)
        for item in results:
            city = item.get('name', '')
            state = item.get('state', '')
            country_code = item.get('country', '')
            country_name = COUNTRY_NAMES.get(country_code.upper(), country_code)

            if state:
                region = f"{state}, {country_name}"
            else:
                region = country_name

            search_name = f"{city},{country_code.upper()}"
            suggestions.append({
                'city': city,
                'state': state,
                'country_code': country_code,
                'country_name': country_name,
                'region': region,
                'search_name': search_name,
            })
    except Exception as exc:
        logger.warning("Autocomplete API failure: %s", exc)
        api_failed = True
        if "connection" in str(exc).lower() or "timeout" in str(exc).lower() or "connect" in str(exc).lower():
            api_network_error = True

    # 2. Supplement from local database if we have fewer than 8 results
    if len(suggestions) < 8:
        query_lower = query.lower()
        local_matches = []
        for city in CITIES_DB:
            if query_lower in city['name'].lower():
                local_matches.append(city)

        # Sort: prefix match first, then pop desc
        def get_sort_key(c):
            name_lower = c['name'].lower()
            starts_with = 0 if name_lower.startswith(query_lower) else 1
            return (starts_with, -c['pop'], c['name'])

        local_matches.sort(key=get_sort_key)

        seen_keys = {(s['city'].lower(), s['country_code'].lower()) for s in suggestions}
        for item in local_matches:
            city_name = item['name']
            country_code = item['country']
            key = (city_name.lower(), country_code.lower())
            if key in seen_keys:
                continue
            seen_keys.add(key)

            state = item['state']
            country_name = COUNTRY_NAMES.get(country_code.upper(), country_code)

            if state:
                region = f"{state}, {country_name}"
            else:
                region = country_name

            search_name = f"{city_name},{country_code.upper()}"
            suggestions.append({
                'city': city_name,
                'state': state,
                'country_code': country_code,
                'country_name': country_name,
                'region': region,
                'search_name': search_name,
            })
            if len(suggestions) >= 8:
                break

    # 3. Check if we ended up with no suggestions and handle errors
    if not suggestions:
        if api_network_error:
            return JsonResponse({'error': 'Unable to fetch suggestions.'}, status=200)
        else:
            return JsonResponse({'error': 'No cities found.'}, status=200)

    return JsonResponse(suggestions[:8], safe=False)
