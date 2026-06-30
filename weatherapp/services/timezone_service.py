import datetime
from typing import Optional


def format_local_time(timestamp: Optional[int], timezone_offset: int, fmt: str = '%I:%M %p') -> str:
    """Format an API Unix timestamp using the city's timezone offset."""
    if timestamp is None:
        return 'N/A'

    local_datetime = datetime.datetime.utcfromtimestamp(timestamp + timezone_offset)
    return local_datetime.strftime(fmt)
