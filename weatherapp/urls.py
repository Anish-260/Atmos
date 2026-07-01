from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('offline/', views.offline, name='offline'),
    path('service-worker.js', views.service_worker, name='service_worker'),
    path('map-tile/<str:layer>/<int:z>/<int:x>/<int:y>.png', views.map_tile, name='weather_map_tile'),
    path('autocomplete/', views.autocomplete, name='autocomplete'),
]
