class AtmosError(Exception):
    """Base exception for the Atmos Weather Application."""
    pass


class CityValidationError(AtmosError):
    """Exception raised when a city search input is empty or invalid."""
    pass


class WeatherAPIError(AtmosError):
    """Exception raised for general external weather service errors."""
    pass


class CityNotFoundError(WeatherAPIError):
    """Raised when the city is not found by the API (HTTP 404)."""
    pass


class RateLimitExceededError(WeatherAPIError):
    """Raised when the weather API rate limit is exceeded (HTTP 429)."""
    pass


class AuthenticationError(WeatherAPIError):
    """Raised when the weather API key is missing or invalid (HTTP 401)."""
    pass
