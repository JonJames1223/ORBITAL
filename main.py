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
                minimum = parse_measurement(diameter["estimated_diameter_min"])
                maximum = parse_measurement(diameter["estimated_diameter_max"])
                if minimum > maximum:
                    raise ValueError("Invalid diameter range")
                distance, velocity = parse_earth_approach(asteroid["close_approach_data"], date)
            except (KeyError, TypeError, ValueError, OverflowError):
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
        print("\n----------------------------------------")
        print(f"Asteroid: {asteroid['name']}")
        print(f"Approach Date: {asteroid['date']}")
        print(f"Estimated Diameter: {asteroid['diameter_min_m']:,.2f} - {asteroid['diameter_max_m']:,.2f} m")
        print(f"Relative Velocity: {asteroid['velocity_kmh']:,.2f} km/h")
        print(f"Miss Distance: {asteroid['miss_distance_km']:,.2f} km")
        if asteroid["hazardous"]:
            print("Potentially Hazardous: Yes")
        else:
            print("Potentially Hazardous: No")
        print("----------------------------------------\n")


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


def default_date_range():
    today = date.today()
    end_date = today + timedelta(days=6)
    return today.isoformat(), end_date.isoformat()


def get_date_range():
    print("1. View the next 7 days\n2. Enter a custom date range")
    while True:
        user_input = input("Select an option: ")
        if user_input == "1":
            return default_date_range()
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


def get_sort_options():
    fields = {"1": "distance", "2": "diameter", "3": "velocity", "4": "date"}
    print("1. Miss distance\n2. Maximum estimated diameter\n3. Velocity\n4. Approach date")
    while True:
        choice = input("Sort by (1-4): ").strip()
        if choice in fields:
            break
        print("Choose a number from 1 to 4.")

    while True:
        order = input("1. Ascending or 2. Descending: ").strip()
        if order in ("1", "2"):
            return fields[choice], order == "2"
        print("Choose 1 or 2.")


def asteroid_menu(asteroids):
    while True:
        print("1. View all asteroids")
        print("2. View closest asteroid")
        print("3. View largest asteroid")
        print("4. View fastest asteroid")
        print("5. View potentially hazardous asteroids")
        print("6. Sort asteroids")
        print("7. Change date range")
        print("8. Exit")
        user_input = input("Select an option: ").strip()
        if user_input == "1":
            display_asteroids(asteroids)
        elif user_input == "2":
            closest = find_closest_asteroid(asteroids)
            display_asteroids([closest] if closest is not None else [])
        elif user_input == "3":
            largest = find_largest_asteroid(asteroids)
            display_asteroids([largest] if largest is not None else [])
        elif user_input == "4":
            fastest = find_fastest_asteroid(asteroids)
            display_asteroids([fastest] if fastest is not None else [])
        elif user_input == "5":
            hazardous = filter_hazardous_asteroids(asteroids)
            if hazardous:
                display_asteroids(hazardous)
            else:
                print("No potentially hazardous asteroids found in this date range.")
        elif user_input == "6":
            sort_by, descending = get_sort_options()
            display_asteroids(sort_asteroids(asteroids, sort_by, descending))
        elif user_input == "7":
            return get_date_range()
        elif user_input == "8":
            return
        else:
            print("Choose a number from 1 to 8.")


def load_asteroids(start_date, end_date):
    try:
        data = fetch_asteroids(start_date, end_date)
        return parse_asteroids(data)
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
    print(message, file=sys.stderr)
    return None


def main():
    print("========== ORBITAL ==========")
    current_range = default_date_range()
    asteroids = load_asteroids(*current_range)
    if asteroids is None:
        return 1

    while True:
        print(f"Date range: {current_range[0]} to {current_range[1]}")
        new_range = asteroid_menu(asteroids)
        if new_range is None:
            return 0
        if new_range == current_range:
            continue

        new_asteroids = load_asteroids(*new_range)
        if new_asteroids is not None:
            current_range = new_range
            asteroids = new_asteroids
        else:
            print("Keeping the previous date range.")


if __name__ == "__main__":
    raise SystemExit(main())
