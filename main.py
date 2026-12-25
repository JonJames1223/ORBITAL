import os
import sys
from math import isfinite

import requests
from datetime import date, timedelta
from dotenv import load_dotenv
from requests.exceptions import (
    ConnectionError,
    HTTPError,
    JSONDecodeError,
    RequestException,
    Timeout,
)

load_dotenv()
API_KEY = os.getenv("NASA_API_KEY", "").strip()
BASE_URL = "https://api.nasa.gov/neo/rest/v1/feed"


class OrbitalError(Exception):
    """A configuration or data error with a message safe to show the user."""


def fetch_asteroids(start_date, end_date):
    if not API_KEY:
        raise OrbitalError("Missing NASA_API_KEY. Set it in your .env file.")

    params = {
        "api_key": API_KEY,
        "start_date": start_date,
        "end_date": end_date,
    }
    response = requests.get(BASE_URL, params=params, timeout=10)
    response.raise_for_status()
    return response.json()


def parse_measurement(value):
    if isinstance(value, bool):
        raise ValueError("Invalid measurement")
    number = float(value)
    if not isfinite(number) or number < 0:
        raise ValueError("Invalid measurement")
    return number


def parse_asteroids(data):
    if not isinstance(data, dict) or not isinstance(data.get("near_earth_objects"), dict):
        raise OrbitalError("NASA returned an unexpected asteroid feed.")

    asteroid_list = []
    skipped = 0
    for date, asteroids in data["near_earth_objects"].items():
        if not isinstance(asteroids, list):
            raise OrbitalError("NASA returned an invalid daily asteroid list.")

        for asteroid in asteroids:
            try:
                name = asteroid["name"]
                hazardous = asteroid["is_potentially_hazardous_asteroid"]
                if not isinstance(name, str) or not name.strip() or not isinstance(hazardous, bool):
                    raise ValueError("Invalid asteroid details")

                diameter = asteroid["estimated_diameter"]["meters"]
                approach = asteroid["close_approach_data"][0]
                minimum = parse_measurement(diameter["estimated_diameter_min"])
                maximum = parse_measurement(diameter["estimated_diameter_max"])
                if minimum > maximum:
                    raise ValueError("Invalid diameter range")
                distance = parse_measurement(approach["miss_distance"]["kilometers"])
                velocity = parse_measurement(approach["relative_velocity"]["kilometers_per_hour"])
            except (KeyError, IndexError, TypeError, ValueError, OverflowError):
                skipped += 1
                continue

            asteroid_list.append({
                "name": name,
                "date": date,
                "hazardous": hazardous,
                "diameter_min_m": minimum,
                "diameter_max_m": maximum,
                "miss_distance_km": distance,
                "velocity_kmh": velocity,
            })

    if skipped and not asteroid_list:
        raise OrbitalError("All asteroid records were incomplete or invalid.")
    if skipped:
        print(f"Incomplete or invalid asteroid records skipped: {skipped}", file=sys.stderr)
    return asteroid_list


def find_closest_asteroid(asteroids):
    if not asteroids:
        return None
    closest = min(asteroids, key=lambda asteroid: asteroid.get("miss_distance_km"))
    return closest


def find_largest_asteroid(asteroids):
    if not asteroids:
        return None
    largest = max(asteroids, key=lambda asteroid: asteroid.get("diameter_max_m"))
    return largest

def filter_hazardous_asteroids(asteroids):
    hazard_asteroids = []
    for asteroid in asteroids:
        if asteroid.get("hazardous") == True:
            hazard_asteroids.append(asteroid)
    return hazard_asteroids


def display_asteroids(asteroids):
    if not asteroids:
        print("No current data available!")
    for asteroid in asteroids:
        print(f"Asteroid: {asteroid['name']}")
        print(f"Approach Date: {asteroid['date']}")
        print(f"Estimated Diameter: {asteroid['diameter_min_m']:,.2f} - {asteroid['diameter_max_m']:,.2f} m")
        print(f"Relative Velocity: {asteroid['velocity_kmh']:,.2f} km/h")
        print(f"Miss Distance: {asteroid['miss_distance_km']:,.2f} km")
        if asteroid["hazardous"]:
            print("Potentially Hazardous: Yes")
        else:
            print("Potentially Hazardous: No")
        print("----------------------------------------")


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
    if (end - start).days > 6:
        raise ValueError("Choose a range of 7 days or fewer, including both the start and end dates.")


def get_date_range():
    print("1. View the next 7 days\n2. Enter a custom date range")
    while True:
        user_input = input("Select an option: ")
        if user_input == "1":
            today = date.today()
            end_date = today + timedelta(days=6)
            return today.isoformat(), end_date.isoformat()
        elif user_input == "2":
            start_date = input("Enter start date (YYYY-MM-DD): ").strip()
            end_date = input("Enter end date (YYYY-MM-DD): ").strip()

            try:
                validate_date_range(start_date, end_date)
            except ValueError as err:
                print(f"Invalid date range: {err}")
                continue
            return start_date, end_date

        else:
            print("Must input '1' or '2'")

def find_fastest_asteroid(asteroids):
    if not asteroids:
        return None
    fastest = max(asteroids, key=lambda asteroid: asteroid.get("velocity_kmh"))
    return fastest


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

def asteroid_menu(asteroids):
    pass
    #implementing interactive terminal menu next


def main():
    print("========== ORBITAL ==========")
    start_date, end_date = get_date_range()

    try:
        data = fetch_asteroids(start_date, end_date)
        parsed_asteroids = parse_asteroids(data)
    except OrbitalError as err:
        message = str(err)
    except Timeout:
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
    else:
        closest = find_closest_asteroid(parsed_asteroids)
        largest = find_largest_asteroid(parsed_asteroids)
        hazard = filter_hazardous_asteroids(parsed_asteroids)
        display_asteroids(parsed_asteroids)
        return 0

    print(message, file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
