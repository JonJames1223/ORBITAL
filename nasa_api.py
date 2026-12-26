"""Fetch the NASA NeoWs feed and translate request failures into safe errors."""

import os

import requests
from requests.exceptions import (
    ConnectionError,
    HTTPError,
    JSONDecodeError,
    RequestException,
    Timeout,
)

from asteroids import OrbitalError, validate_date_range

BASE_URL = "https://api.nasa.gov/neo/rest/v1/feed"


def http_error_message(status):
    if status == 400:
        return "NASA rejected the request. Check the date range."
    if status in (401, 403):
        return "NASA denied access. Check your NASA_API_KEY."
    if status == 404:
        return "NASA could not find the asteroid feed. Check the feed URL."
    if status == 429:
        return "NASA's request limit was reached. Try again later."
    if status is not None and 500 <= status < 600:
        return f"NASA returned a server error (HTTP {status}). Try again later."
    if status is None:
        return "The NASA request failed."
    return f"The NASA request failed (HTTP {status})."


def fetch_asteroids(start_date, end_date):
    """Return the raw feed for an inclusive date range."""
    validate_date_range(start_date, end_date)
    api_key = os.getenv("NASA_API_KEY", "").strip()
    if not api_key:
        raise OrbitalError("Missing NASA_API_KEY. Set it in your .env file.")

    params = {"api_key": api_key, "start_date": start_date, "end_date": end_date}
    try:
        response = requests.get(BASE_URL, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except Timeout:
        # A connection timeout is also a ConnectionError.
        message = "NASA took too long to respond. Please try again later."
    except ConnectionError:
        message = "Unable to connect to NASA. Please check your internet connection."
    except HTTPError as err:
        status = err.response.status_code if err.response is not None else None
        message = http_error_message(status)
    except JSONDecodeError:
        message = "NASA returned an unreadable response. Please try again later."
    except RequestException:
        message = "Unable to retrieve asteroid data from NASA. Please try again later."

    # Raise outside the handlers so a traceback cannot include the request URL and key.
    raise OrbitalError(message)
