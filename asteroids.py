"""NeoWs encounter parsing, date rules, and asteroid comparisons."""

import logging
from datetime import date, timedelta
from math import isfinite

logger = logging.getLogger(__name__)
MAX_RANGE_DAYS = 7


class OrbitalError(Exception):
    """A configuration or data error with a message safe to show the user."""


def default_date_range():
    today = date.today()
    end_date = today + timedelta(days=MAX_RANGE_DAYS - 1)
    return today.isoformat(), end_date.isoformat()


def validate_date_range(start_date, end_date):
    try:
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
    except ValueError as err:
        raise ValueError("Enter valid calendar dates in YYYY-MM-DD format.") from err

    if start.isoformat() != start_date or end.isoformat() != end_date:
        raise ValueError("Use YYYY-MM-DD for both dates, including the hyphens.")
    if end < start:
        raise ValueError("The end date cannot be earlier than the start date.")
    if (end - start).days + 1 > MAX_RANGE_DAYS:
        raise ValueError(
            f"Choose a range of {MAX_RANGE_DAYS} days or fewer, including both the start and end dates."
        )


def parse_measurement(value):
    if isinstance(value, bool):
        raise ValueError("Invalid measurement")
    number = float(value)
    if not isfinite(number) or number < 0:
        raise ValueError("Invalid measurement")
    return number


def parse_earth_approach(approaches, feed_date):
    """Return the distance and velocity of the closest valid Earth pass on this date."""
    if not isinstance(approaches, list):
        raise ValueError("Invalid close approach list")

    closest = None
    for approach in approaches:
        if not isinstance(approach, dict):
            continue
        if approach.get("orbiting_body") != "Earth":
            continue
        if approach.get("close_approach_date") != feed_date:
            continue

        try:
            distance = parse_measurement(approach["miss_distance"]["kilometers"])
            velocity = parse_measurement(approach["relative_velocity"]["kilometers_per_hour"])
        except (KeyError, TypeError, ValueError, OverflowError):
            continue

        if closest is None or distance < closest[0]:
            closest = (distance, velocity)

    if closest is None:
        raise ValueError("No valid Earth approach for the feed date")
    return closest


def _parse_asteroid(asteroid, feed_date):
    name = asteroid["name"]
    hazardous = asteroid["is_potentially_hazardous_asteroid"]
    if not isinstance(name, str) or not name.strip() or not isinstance(hazardous, bool):
        raise ValueError("Invalid asteroid details")

    diameter = asteroid["estimated_diameter"]["meters"]
    minimum = parse_measurement(diameter["estimated_diameter_min"])
    maximum = parse_measurement(diameter["estimated_diameter_max"])
    if minimum > maximum:
        raise ValueError("Invalid diameter range")

    distance, velocity = parse_earth_approach(asteroid["close_approach_data"], feed_date)
    return {
        "name": name,
        "date": feed_date,
        "hazardous": hazardous,
        "diameter_min_m": minimum,
        "diameter_max_m": maximum,
        "miss_distance_km": distance,
        "velocity_kmh": velocity,
    }


def parse_asteroids(data):
    """Return usable records, distinguishing an empty feed from an invalid one."""
    if not isinstance(data, dict) or not isinstance(data.get("near_earth_objects"), dict):
        raise OrbitalError("NASA returned an unexpected asteroid feed.")

    records = []
    skipped = 0
    for feed_date, asteroids in data["near_earth_objects"].items():
        if not isinstance(asteroids, list):
            raise OrbitalError("NASA returned an invalid daily asteroid list.")

        for asteroid in asteroids:
            try:
                records.append(_parse_asteroid(asteroid, feed_date))
            except (KeyError, TypeError, ValueError, OverflowError):
                skipped += 1

    if skipped and not records:
        raise OrbitalError("All asteroid records were incomplete or invalid.")
    if skipped:
        logger.warning("Incomplete or invalid asteroid records skipped: %d", skipped)
    return records


def find_closest_asteroid(asteroids):
    return min(asteroids, key=lambda asteroid: asteroid["miss_distance_km"], default=None)


def find_largest_asteroid(asteroids):
    """Compare the upper bounds of the estimated diameter ranges."""
    return max(asteroids, key=lambda asteroid: asteroid["diameter_max_m"], default=None)


def find_fastest_asteroid(asteroids):
    return max(asteroids, key=lambda asteroid: asteroid["velocity_kmh"], default=None)


def filter_hazardous_asteroids(asteroids):
    return [asteroid for asteroid in asteroids if asteroid["hazardous"]]


def sort_asteroids(asteroids, sort_by, descending=False):
    fields = {
        "distance": "miss_distance_km",
        "diameter": "diameter_max_m",
        "velocity": "velocity_kmh",
        "date": "date",
    }
    field = fields.get(sort_by, sort_by)
    if field not in fields.values():
        raise ValueError("Sort by distance, diameter, velocity, or date.")

    return sorted(asteroids, key=lambda asteroid: asteroid[field], reverse=descending)
