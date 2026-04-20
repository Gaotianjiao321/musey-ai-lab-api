"""
Datetime utilities for timezone-aware operations.
"""
from datetime import datetime, timezone, timedelta
from typing import Optional


def get_current_datetime() -> datetime:
    """
    Get current datetime with UTC timezone.

    Returns:
        Current datetime in UTC
    """
    return datetime.now(timezone.utc)


def get_current_timestamp() -> int:
    """
    Get current Unix timestamp in seconds.

    Returns:
        Current timestamp as integer
    """
    return int(datetime.now(timezone.utc).timestamp())


def datetime_to_timestamp(dt: datetime) -> int:
    """
    Convert datetime to Unix timestamp.

    Args:
        dt: Datetime object to convert

    Returns:
        Unix timestamp in seconds
    """
    return int(dt.timestamp())


def timestamp_to_datetime(timestamp: int) -> datetime:
    """
    Convert Unix timestamp to datetime.

    Args:
        timestamp: Unix timestamp in seconds

    Returns:
        Datetime object in UTC
    """
    return datetime.fromtimestamp(timestamp, tz=timezone.utc)


def get_expires_datetime(
    minutes: Optional[int] = None,
    hours: Optional[int] = None,
    days: Optional[int] = None,
) -> datetime:
    """
    Get a future datetime from now.

    Args:
        minutes: Number of minutes to add
        hours: Number of hours to add
        days: Number of days to add

    Returns:
        Future datetime in UTC
    """
    delta = timedelta(
        minutes=minutes or 0,
        hours=hours or 0,
        days=days or 0,
    )
    return datetime.now(timezone.utc) + delta
