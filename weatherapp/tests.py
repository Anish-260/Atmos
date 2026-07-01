import json
import os
from unittest.mock import patch

import requests
from django.core.cache import cache
from django.test import TestCase, override_settings

from . import preferences, services


class FakeResponse:
    """Small response double for requests.get."""

    def __init__(self, status_code, payload=None, content=b'', headers=None):
        self.status_code = status_code
        self.payload = payload or {}
        self.text = json.dumps(self.payload)
        self.content = content
        self.headers = headers or {}

    def json(self):
        return self.payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f'{self.status_code} error')


def current_payload(city_query='London'):
    city_name = city_query.split(',', 1)[0]
    return {
        'weather': [{'description': 'clear sky', 'icon': '01d'}],
        'main': {'temp': 26.4, 'feels_like': 27.1, 'humidity': 62, 'pressure': 1012},
        'wind': {'speed': 3.5},
        'visibility': 10000,
        'sys': {'country': 'GB', 'sunrise': 1719980000, 'sunset': 1720029000},
        'coord': {'lat': 51.5072, 'lon': -0.1276},
        'timezone': 3600,
        'name': city_name,
    }


def forecast_payload():
    items = []
    base = 1719980000
    for index in range(40):
        items.append(
            {
                'dt': base + index * 10800,
                'main': {'temp': 20 + (index % 6), 'humidity': 55 + (index % 10)},
                'weather': [{'description': 'scattered clouds', 'icon': '03d'}],
                'pop': min(0.1 + index * 0.01, 0.9),
            }
        )
    return {'list': items}


def dashboard_payload(unit='metric', city='London'):
    labels = services.unit_labels(unit)
    weather_obj = services.apply_units_to_weather(services.format_current_weather(current_payload(city), city), unit)
    hourly = services.format_hourly_forecast(forecast_payload(), weather_obj.timezone_offset, unit)
    daily = services.format_daily_forecast(forecast_payload(), weather_obj.timezone_offset, unit)

    # Convert weather dataclass to dict
    weather = {
        'city': weather_obj.city,
        'query': weather_obj.query,
        'country': weather_obj.country,
        'description': weather_obj.description,
        'icon': weather_obj.icon,
        'icon_url': weather_obj.icon_url,
        'animated_icon_class': weather_obj.animated_icon_class,
        'temperature_c': weather_obj.temperature_c,
        'feels_like_c': weather_obj.feels_like_c,
        'humidity': weather_obj.humidity,
        'pressure': weather_obj.pressure,
        'wind_speed_ms': weather_obj.wind_speed_ms,
        'visibility': weather_obj.visibility,
        'sunrise': weather_obj.sunrise,
        'sunset': weather_obj.sunset,
        'latitude': weather_obj.latitude,
        'longitude': weather_obj.longitude,
        'timezone_offset': weather_obj.timezone_offset,
        'date': weather_obj.date,
        'temperature': weather_obj.temperature,
        'feels_like': weather_obj.feels_like,
        'wind_speed': weather_obj.wind_speed,
        'temperature_unit': weather_obj.temperature_unit,
        'wind_unit': weather_obj.wind_unit,
    }

    # Convert hourly dataclasses to dicts
    hourly_dicts = [{
        'time': item.time,
        'temperature': item.temperature,
        'temperature_unit': item.temperature_unit,
        'icon_url': item.icon_url,
        'description': item.description,
        'rain_probability': item.rain_probability,
        'animated_icon_class': item.animated_icon_class,
    } for item in hourly]

    # Convert daily dataclasses to dicts
    daily_dicts = [{
        'label': item.label,
        'date': item.date,
        'high': item.high,
        'low': item.low,
        'temperature_unit': item.temperature_unit,
        'humidity': item.humidity,
        'rain_probability': item.rain_probability,
        'description': item.description,
        'icon_url': item.icon_url,
    } for item in daily]

    # Convert charts dataclass to dict
    charts_obj = services.build_charts(hourly, daily)
    charts = {
        'hourly_labels': charts_obj.hourly_labels,
        'hourly_temperatures': charts_obj.hourly_temperatures,
        'hourly_rain': charts_obj.hourly_rain,
        'daily_labels': charts_obj.daily_labels,
        'daily_highs': charts_obj.daily_highs,
        'daily_lows': charts_obj.daily_lows,
    }

    # Convert map dataclass to dict
    map_obj = services.build_map_layers(51.5072, -0.1276)
    map_layers_dict = [{
        'key': layer.key,
        'label': layer.label,
        'z': layer.z,
        'x': layer.x,
        'y': layer.y,
    } for layer in map_obj.layers]
    map_data = {
        'latitude': map_obj.latitude,
        'longitude': map_obj.longitude,
        'zoom': map_obj.zoom,
        'x': map_obj.x,
        'y': map_obj.y,
        'layers': map_layers_dict,
    }

    return {
        'weather': weather,
        'hourly_forecast': hourly_dicts,
        'daily_forecast': daily_dicts,
        'air_quality': {'aqi': 2, 'label': 'Fair', 'advice': 'Acceptable air quality', 'pm25': 7.2, 'pm10': 12.4},
        'environmental': {'uv_index': 5.2, 'uv_label': 'Moderate', 'rain_probability': 34},
        'charts': charts,
        'map': map_data,
        'image_url': services.DEFAULT_IMAGE_URL,
        'unit': unit,
        'unit_labels': labels,
    }


@override_settings(ALLOWED_HOSTS=['127.0.0.1', 'testserver'])
class WeatherAppTests(TestCase):
    def setUp(self):
        cache.clear()
        self.env = patch.dict(
            os.environ,
            {
                'OPENWEATHERMAP_API_KEY': 'test-openweather-key',
                'PIXABAY_API_KEY': 'test-pixabay-key',
            },
        )
        self.env.start()

    def tearDown(self):
        self.env.stop()
        cache.clear()

    def test_normalize_city_examples_and_invalid_input(self):
        examples = {
            'kolkata': 'Kolkata',
            'new york': 'New York',
            'NEW YORK': 'New York',
            'london': 'London',
            'New York,US': 'New York,US',
            'Los Angeles': 'Los Angeles',
            'San Francisco': 'San Francisco',
            'LA': 'LA',
        }

        for raw_city, expected in examples.items():
            with self.subTest(raw_city=raw_city):
                self.assertEqual(services.normalize_city(raw_city), expected)

        for raw_city in ('', '   ', '12345', '@@@'):
            with self.subTest(raw_city=repr(raw_city)):
                with self.assertRaises(services.CityValidationError):
                    services.normalize_city(raw_city)

    @patch('weatherapp.api_clients.openweather.requests.get')
    def test_current_weather_is_cached_and_unit_converted(self, mock_get):
        mock_get.return_value = FakeResponse(200, current_payload('London'))

        first = services.fetch_current_weather(city_query='London')
        second = services.fetch_current_weather(city_query='London')
        imperial = services.apply_units_to_weather(first, 'imperial')

        self.assertEqual(first, second)
        self.assertEqual(mock_get.call_count, 1)
        self.assertEqual(imperial.temperature_unit, 'F')
        self.assertGreater(imperial.temperature, first.temperature_c)

    def test_weather_error_messages_by_status(self):
        for status_code, message in {401: 'Invalid API key.', 404: 'City not found.', 429: 'API limit exceeded.', 500: 'Weather service unavailable.'}.items():
            with self.subTest(status_code=status_code):
                with patch('weatherapp.api_clients.openweather.requests.get', return_value=FakeResponse(status_code, {'message': message})):
                    with self.assertRaisesRegex(services.WeatherAPIError, message):
                        services.fetch_current_weather(city_query='London')
                cache.clear()

    @patch('weatherapp.api_clients.openweather.requests.get', side_effect=requests.Timeout)
    def test_timeout_message(self, mock_get):
        with self.assertRaisesRegex(services.WeatherAPIError, 'Request timed out.'):
            services.fetch_current_weather(city_query='London')

    @patch('weatherapp.api_clients.openweather.requests.get', side_effect=requests.ConnectionError)
    def test_network_error_message(self, mock_get):
        with self.assertRaisesRegex(services.WeatherAPIError, 'Check your internet connection.'):
            services.fetch_current_weather(city_query='London')

    def test_forecast_air_quality_environment_and_charts(self):
        hourly = services.format_hourly_forecast(forecast_payload(), 3600, 'metric')
        daily = services.format_daily_forecast(forecast_payload(), 3600, 'metric')
        air = services.format_air_quality({'list': [{'main': {'aqi': 2}, 'components': {'pm2_5': 4.5, 'pm10': 9.1}}]})
        environment = services.format_environmental_data({'hourly': {'uv_index': [2.1, 5.4], 'precipitation_probability': [20, 60]}}, 10)
        charts = services.build_charts(hourly, daily)

        self.assertEqual(len(hourly), 8)
        self.assertEqual(len(daily), 5)
        self.assertEqual(air.label, 'Fair')
        self.assertEqual(environment['rain_probability'], 60)
        self.assertEqual(len(charts.hourly_temperatures), 8)

    def test_map_tile_coordinates_and_tile_proxy_fetch(self):
        tile = services.tile_coordinates(51.5072, -0.1276, zoom=5)
        self.assertEqual(set(tile.keys()), {'z', 'x', 'y'})

        with patch('weatherapp.api_clients.openweather.requests.get', return_value=FakeResponse(200, content=b'png', headers={'Content-Type': 'image/png'})):
            content, content_type = services.fetch_map_tile('clouds_new', tile['z'], tile['x'], tile['y'])

        self.assertEqual(content, b'png')
        self.assertEqual(content_type, 'image/png')

    def test_preferences_track_recent_favourites_and_units(self):
        session = self.client.session
        preferences.add_recent_search(session, 'London')
        preferences.add_recent_search(session, 'Paris')
        preferences.add_recent_search(session, 'London')
        added = preferences.toggle_favourite(session, 'London')
        preferences.set_unit(session, 'imperial')

        self.assertTrue(added)
        self.assertEqual(preferences.session_list(session, preferences.RECENT_KEY), ['London', 'Paris'])
        self.assertTrue(preferences.is_favourite(session, 'London'))
        self.assertEqual(preferences.selected_unit(session), 'imperial')

    def test_pixabay_fallback_chooses_highest_quality_relevant_image(self):
        responses = [
            FakeResponse(200, {'hits': [{'id': 1, 'tags': 'london landmark city', 'largeImageURL': 'https://example.com/london-small.jpg', 'imageWidth': 1600, 'imageHeight': 900, 'likes': 100}]}),
            FakeResponse(200, {'hits': [{'id': 2, 'tags': 'london downtown city', 'largeImageURL': 'https://example.com/london-large.jpg', 'imageWidth': 3200, 'imageHeight': 1800, 'likes': 150}]}),
            FakeResponse(200, {'hits': []}),
            FakeResponse(200, {'hits': []}),
            FakeResponse(200, {'hits': []}),
        ]

        with patch('weatherapp.api_clients.pixabay.requests.get', side_effect=responses) as mock_get:
            image_url = services.get_best_city_image('London')

        self.assertEqual(image_url, 'https://example.com/london-large.jpg')
        self.assertEqual(mock_get.call_count, 5)

    def test_best_city_image_ignores_blurry_duplicates_and_wrong_cities(self):
        responses = [
            FakeResponse(200, {'hits': [
                {'id': 10, 'tags': 'paris skyline city', 'largeImageURL': 'https://example.com/paris.jpg', 'imageWidth': 6000, 'imageHeight': 3200},
                {'id': 11, 'tags': 'london blurry background', 'largeImageURL': 'https://example.com/blurry.jpg', 'imageWidth': 5000, 'imageHeight': 3000},
                {'id': 12, 'tags': 'london landmark city', 'largeImageURL': 'https://example.com/london-valid.jpg', 'imageWidth': 2800, 'imageHeight': 1600},
                {'id': 12, 'tags': 'london landmark city', 'largeImageURL': 'https://example.com/duplicate.jpg', 'imageWidth': 7000, 'imageHeight': 4000},
            ]}),
            FakeResponse(200, {'hits': []}),
            FakeResponse(200, {'hits': []}),
            FakeResponse(200, {'hits': []}),
            FakeResponse(200, {'hits': []}),
        ]

        with patch('weatherapp.api_clients.pixabay.requests.get', side_effect=responses):
            self.assertEqual(services.get_best_city_image('London'), 'https://example.com/london-valid.jpg')

    @patch('weatherapp.views.build_weather_dashboard')
    def test_dashboard_renders_portfolio_features(self, mock_dashboard):
        mock_dashboard.return_value = dashboard_payload()

        response = self.client.post('/', {'city': 'London', 'unit': 'metric'}, HTTP_HOST='127.0.0.1')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Hourly Forecast')
        self.assertContains(response, '5-Day Forecast')
        self.assertContains(response, 'Weather Charts')
        self.assertContains(response, 'Air Quality')
        self.assertContains(response, 'UV Index')
        self.assertContains(response, 'Weather Maps')
        self.assertContains(response, 'Save Favourite')
        self.assertContains(response, 'Use Location')

    @patch('weatherapp.views.build_weather_dashboard')
    def test_favourites_recent_searches_and_unit_toggle_render(self, mock_dashboard):
        mock_dashboard.return_value = dashboard_payload(unit='imperial')

        first = self.client.post('/', {'city': 'London', 'unit': 'imperial'}, HTTP_HOST='127.0.0.1')
        second = self.client.post('/', {'city': 'Paris', 'unit': 'imperial'}, HTTP_HOST='127.0.0.1')

        self.assertEqual(first.status_code, 200)
        self.assertContains(second, 'London')
        self.assertContains(second, '&deg;F')
        self.assertContains(second, 'Paris')

    def test_validation_error_renders_inline_without_api_call(self):
        with patch('weatherapp.views.build_weather_dashboard') as mock_dashboard:
            response = self.client.post('/', {'city': '@@@'}, HTTP_HOST='127.0.0.1')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please enter a valid city name.')
        mock_dashboard.assert_not_called()

    def test_offline_and_service_worker_routes(self):
        offline = self.client.get('/offline/', HTTP_HOST='127.0.0.1')
        service_worker = self.client.get('/service-worker.js', HTTP_HOST='127.0.0.1')

        self.assertEqual(offline.status_code, 200)
        self.assertContains(offline, 'Offline mode')
        self.assertEqual(service_worker.status_code, 200)
        self.assertIn('CACHE_NAME', service_worker.content.decode('utf-8'))

    @patch('weatherapp.views.build_weather_dashboard')
    def test_ajax_dashboard_json_response(self, mock_dashboard):
        mock_dashboard.return_value = dashboard_payload()

        # Perform AJAX GET request
        response = self.client.get('/', {'city': 'London', 'unit': 'metric'}, HTTP_X_REQUESTED_WITH='XMLHttpRequest', HTTP_HOST='127.0.0.1')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['content-type'], 'application/json')
        
        data = response.json()
        self.assertIn('weather', data)
        self.assertIn('hourly_forecast', data)
        self.assertIn('daily_forecast', data)
        self.assertIn('charts', data)
        self.assertIn('map', data)
        self.assertEqual(data['weather']['city'], 'London')
        
        # Test serialization of date strings (should not raise json format error)
        self.assertTrue(isinstance(data['weather']['date'], str))


class AutocompleteTests(TestCase):
    @patch('weatherapp.views.CITIES_DB', [])
    @patch('weatherapp.api_clients.openweather.fetch_city_suggestions')
    def test_autocomplete_success(self, mock_fetch):
        mock_fetch.return_value = [
            {'name': 'Kolkata', 'state': 'West Bengal', 'country': 'IN'},
            {'name': 'Kanpur', 'state': 'Uttar Pradesh', 'country': 'IN'},
        ]
        
        response = self.client.get('/autocomplete/', {'q': 'Kol'}, HTTP_HOST='127.0.0.1')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['content-type'], 'application/json')
        
        data = response.json()
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]['city'], 'Kolkata')
        self.assertEqual(data[0]['region'], 'West Bengal, India')
        self.assertEqual(data[0]['search_name'], 'Kolkata,IN')
        self.assertEqual(data[1]['city'], 'Kanpur')
        self.assertEqual(data[1]['region'], 'Uttar Pradesh, India')
        self.assertEqual(data[1]['search_name'], 'Kanpur,IN')

    def test_autocomplete_query_too_short(self):
        response = self.client.get('/autocomplete/', {'q': ''}, HTTP_HOST='127.0.0.1')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data, [])

    @patch('weatherapp.views.CITIES_DB', [
        {'name': 'Kolkata', 'state': 'West Bengal', 'country': 'IN', 'pop': 98},
        {'name': 'Kanpur', 'state': 'Uttar Pradesh', 'country': 'IN', 'pop': 89},
    ])
    def test_autocomplete_one_character_query(self):
        response = self.client.get('/autocomplete/', {'q': 'K'}, HTTP_HOST='127.0.0.1')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]['city'], 'Kolkata')
        self.assertEqual(data[1]['city'], 'Kanpur')

    @patch('weatherapp.views.CITIES_DB', [])
    @patch('weatherapp.api_clients.openweather.fetch_city_suggestions')
    def test_autocomplete_error_handling(self, mock_fetch):
        from .exceptions import WeatherAPIError
        mock_fetch.side_effect = WeatherAPIError('Timeout.')
        
        response = self.client.get('/autocomplete/', {'q': 'Zzzzzzz'}, HTTP_HOST='127.0.0.1')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['error'], 'Unable to fetch suggestions.')

    @patch('weatherapp.views.CITIES_DB', [
        {'name': 'Kolkata', 'state': 'West Bengal', 'country': 'IN', 'pop': 98},
        {'name': 'Kolhapur', 'state': 'Maharashtra', 'country': 'IN', 'pop': 78},
        {'name': 'Kollam', 'state': 'Kerala', 'country': 'IN', 'pop': 22},
        {'name': 'Kolar', 'state': 'Karnataka', 'country': 'IN', 'pop': 20},
        {'name': 'Kolhapur District', 'state': 'Maharashtra', 'country': 'IN', 'pop': 18},
        {'name': 'Kollam Beach', 'state': 'Kerala', 'country': 'IN', 'pop': 17},
        {'name': 'Kolar Gold Fields', 'state': 'Karnataka', 'country': 'IN', 'pop': 16},
        {'name': 'Kolkata Port', 'state': 'West Bengal', 'country': 'IN', 'pop': 15},
        {'name': 'Kolhapur Town', 'state': 'Maharashtra', 'country': 'IN', 'pop': 14},
    ])
    @patch('weatherapp.api_clients.openweather.fetch_city_suggestions')
    def test_autocomplete_local_supplement(self, mock_fetch):
        mock_fetch.return_value = [
            {'name': 'Kolkata', 'state': 'West Bengal', 'country': 'IN'}
        ]
        
        response = self.client.get('/autocomplete/', {'q': 'Kol'}, HTTP_HOST='127.0.0.1')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        self.assertEqual(len(data), 8)
        self.assertEqual(data[0]['city'], 'Kolkata')
        self.assertEqual(data[1]['city'], 'Kolhapur')


class FavouriteToggleTests(TestCase):
    @patch('weatherapp.views.build_weather_dashboard')
    def test_toggle_favourite_add_new(self, mock_dashboard):
        mock_dashboard.return_value = dashboard_payload(city='Kolkata')
        
        response = self.client.post('/', {
            'action': 'toggle_favourite',
            'city': 'Kolkata,IN',
            'button_text': '♡ Save Favourite'
        }, HTTP_X_REQUESTED_WITH='XMLHttpRequest', HTTP_HOST='127.0.0.1')
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['is_favourite'])
        self.assertIn('Kolkata,IN', data['favourite_cities'])
        self.assertTrue(data['show_alert'])
        self.assertEqual(data['alert_message'], 'Added Kolkata,IN to favourites.')
        self.assertEqual(data['alert_type'], 'success')

    @patch('weatherapp.views.build_weather_dashboard')
    def test_toggle_favourite_already_saved(self, mock_dashboard):
        mock_dashboard.return_value = dashboard_payload(city='Kolkata')
        
        session = self.client.session
        session[preferences.FAVOURITES_KEY] = ['Kolkata,IN']
        session.save()
        
        response = self.client.post('/', {
            'action': 'toggle_favourite',
            'city': 'Kolkata,IN',
            'button_text': '♡ Save Favourite'
        }, HTTP_X_REQUESTED_WITH='XMLHttpRequest', HTTP_HOST='127.0.0.1')
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['is_favourite'])
        self.assertEqual(data['favourite_cities'], ['Kolkata,IN'])
        self.assertTrue(data['show_alert'])
        self.assertEqual(data['alert_message'], 'Already added to favourites.')
        self.assertEqual(data['alert_type'], 'info')

    @patch('weatherapp.views.build_weather_dashboard')
    def test_toggle_favourite_remove(self, mock_dashboard):
        mock_dashboard.return_value = dashboard_payload(city='Kolkata')
        
        session = self.client.session
        session[preferences.FAVOURITES_KEY] = ['Kolkata,IN']
        session.save()
        
        response = self.client.post('/', {
            'action': 'toggle_favourite',
            'city': 'Kolkata,IN',
            'button_text': '❤️ Saved'
        }, HTTP_X_REQUESTED_WITH='XMLHttpRequest', HTTP_HOST='127.0.0.1')
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data['is_favourite'])
        self.assertNotIn('Kolkata,IN', data['favourite_cities'])
        self.assertTrue(data['show_alert'])
        self.assertEqual(data['alert_message'], 'Removed Kolkata,IN from favourites.')
        self.assertEqual(data['alert_type'], 'info')



