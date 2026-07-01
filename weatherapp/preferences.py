from typing import Any, Dict, List


RECENT_KEY = 'weather_recent_searches'
FAVOURITES_KEY = 'weather_favourite_cities'
LAST_CITY_KEY = 'weather_last_city'
UNIT_KEY = 'weather_unit'
MAX_RECENT_SEARCHES = 6
MAX_FAVOURITES = 10


def session_list(session: Dict[str, Any], key: str) -> List[str]:
    """Return a normalized list from the session."""
    value = session.get(key, [])
    return value if isinstance(value, list) else []


def remember_city(session: Dict[str, Any], city_query: str) -> None:
    """Store the last successful city search."""
    session[LAST_CITY_KEY] = city_query
    session.modified = True


def last_city(session: Dict[str, Any], default_city: str) -> str:
    """Return the last successful city search."""
    return session.get(LAST_CITY_KEY) or default_city


def add_recent_search(session: Dict[str, Any], city_query: str) -> None:
    """Add a city to recent searches without duplicates."""
    recent = [city for city in session_list(session, RECENT_KEY) if city.lower() != city_query.lower()]
    recent.insert(0, city_query)
    session[RECENT_KEY] = recent[:MAX_RECENT_SEARCHES]
    session.modified = True


def toggle_favourite(session: Dict[str, Any], city_query: str) -> bool:
    """Toggle a favourite city and return True when it is now favourited."""
    favourites = session_list(session, FAVOURITES_KEY)
    matching = [city for city in favourites if city.lower() == city_query.lower()]
    if matching:
        session[FAVOURITES_KEY] = [city for city in favourites if city.lower() != city_query.lower()]
        session.modified = True
        return False

    favourites.insert(0, city_query)
    session[FAVOURITES_KEY] = favourites[:MAX_FAVOURITES]
    session.modified = True
    return True


def is_favourite(session: Dict[str, Any], city_query: str) -> bool:
    """Return whether a city is currently favourited."""
    return any(city.lower() == city_query.lower() for city in session_list(session, FAVOURITES_KEY))


def set_unit(session: Dict[str, Any], unit: str) -> None:
    """Persist the selected display unit."""
    session[UNIT_KEY] = unit
    session.modified = True


def selected_unit(session: Dict[str, Any], default_unit: str = 'metric') -> str:
    """Return the selected display unit."""
    return session.get(UNIT_KEY) or default_unit
