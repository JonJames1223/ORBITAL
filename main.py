"""Run the ORBITAL command-line application."""

import sys

from dotenv import load_dotenv

from asteroids import OrbitalError, default_date_range, parse_asteroids
from menu import asteroid_menu
from nasa_api import fetch_asteroids


def load_asteroids(start_date, end_date):
    """Return the parsed list, or None if the request or feed failed."""
    try:
        data = fetch_asteroids(start_date, end_date)
        return parse_asteroids(data)
    except OrbitalError as err:
        print(err, file=sys.stderr)
        return None


def main():
    load_dotenv()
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
