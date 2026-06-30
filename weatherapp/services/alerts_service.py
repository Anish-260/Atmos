from typing import List, Dict, Any


def generate_weather_alerts(environmental: Dict[str, Any], air_quality: Dict[str, Any]) -> List[str]:
    """Dynamically generate warning alerts based on UV, precipitation, and AQI indices."""
    alerts = []

    # Check UV index alerts
    uv_index = environmental.get('uv_index', 'N/A')
    if uv_index != 'N/A':
        try:
            uv = float(uv_index)
            if uv >= 8:
                alerts.append("Extreme UV Alert: Avoid midday sun, wear protective clothing.")
            elif uv >= 6:
                alerts.append("UV Advisory: High UV levels. Wear sunscreen.")
        except ValueError:
            pass

    # Check Precipitation alerts
    rain_prob = environmental.get('rain_probability', 0)
    try:
        prob = int(rain_prob)
        if prob >= 70:
            alerts.append("Rain Alert: High probability of precipitation.")
    except ValueError:
        pass

    # Check AQI alerts
    aqi = air_quality.get('aqi', 0)
    try:
        aqi_val = int(aqi)
        if aqi_val == 5:
            alerts.append("Severe Air Quality Alert: Avoid outdoor exertion.")
        elif aqi_val == 4:
            alerts.append("Air Quality Advisory: Poor air quality.")
    except ValueError:
        pass

    return alerts
