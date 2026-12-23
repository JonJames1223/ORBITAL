import requests
import os
import json
from dotenv import load_dotenv
from requests.exceptions import HTTPError, RequestException
 

load_dotenv()
API_KEY = os.getenv("NASA_API_KEY")
BASE_URL = "https://api.nasa.gov/neo/rest/v1/feed"


def fetch_asteroids(start_date, end_date):
    params = {
        "api_key": API_KEY,
        "start_date": start_date,
        "end_date": end_date,
    }


    response = requests.get(BASE_URL, params=params, timeout=10)
    response.raise_for_status()
    return response.json()

def parse_asteroids(data):
    asteroid_list = []
    for date, asteroids in data["near_earth_objects"].items():
        for asteroid in asteroids:
            asteroid_list.append({
                "name": asteroid["name"],
                "date": date,
                "hazardous": asteroid["is_potentially_hazardous_asteroid"],
                "diameter_min_m": float(asteroid["estimated_diameter"]["meters"]["estimated_diameter_min"]),
                "diameter_max_m": float(asteroid["estimated_diameter"]["meters"]["estimated_diameter_max"]),
                "miss_distance_km": float(asteroid["close_approach_data"][0]["miss_distance"]["kilometers"]),
                "velocity_kmh": float(asteroid["close_approach_data"][0]["relative_velocity"]["kilometers_per_hour"])
            })

    return asteroid_list
        


def find_closest_asteroid(asteroids):
    closest = min(asteroids, key=lambda asteroid: asteroid.get("miss_distance_km"))
    return closest


def find_largest_asteroid(asteroids):
    largest = max(asteroids, key=lambda asteroid: asteroid.get("diameter_max_m"))
    return largest

def filter_hazardous_asteroids(asteroids):
    hazard_asteroids = []
    for asteroid in asteroids:
        if asteroid.get("hazardous") == True:
            hazard_asteroids.append(asteroid)
    return hazard_asteroids


def display_asteroids(asteroids):
    pass

def main():
    try:
        data = fetch_asteroids("2026-12-20","2026-12-21")
        count = data["element_count"]
        parsed_asteroids = parse_asteroids(data)
        #print(parsed_asteroids)
        closest = find_closest_asteroid(parsed_asteroids)
        #print(closest)
        largest = find_largest_asteroid(parsed_asteroids)
        #print(largest)
        hazard = filter_hazardous_asteroids(parsed_asteroids)
        print(hazard)

        #for date, asteroids in data["near_earth_objects"].items():
        #    print(f"Date: {date}")
        #    for asteroid in asteroids:
        #        print(f" - {asteroid['name']}")

        #print(f"Total asteriods found: {count}")
    except HTTPError as err:
        print(f"HTTP error: {err.response.status_code} - {err}")

if __name__ == "__main__":
    main()
    