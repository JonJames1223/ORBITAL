"""Terminal prompts and formatting for ORBITAL."""

from asteroids import (
    default_date_range,
    filter_hazardous_asteroids,
    find_closest_asteroid,
    find_fastest_asteroid,
    find_largest_asteroid,
    sort_asteroids,
    validate_date_range,
)


def display_asteroids(asteroids):
    if not asteroids:
        print("No current data available!")

    for asteroid in asteroids:
        print("\n----------------------------------------")
        print(f"Asteroid: {asteroid['name']}")
        print(f"Approach Date: {asteroid['date']}")
        print(
            f"Estimated Diameter: {asteroid['diameter_min_m']:,.2f} - "
            f"{asteroid['diameter_max_m']:,.2f} m"
        )
        print(f"Relative Velocity: {asteroid['velocity_kmh']:,.2f} km/h")
        print(f"Miss Distance: {asteroid['miss_distance_km']:,.2f} km")
        hazardous = "Yes" if asteroid["hazardous"] else "No"
        print(f"Potentially Hazardous: {hazardous}")
        print("----------------------------------------\n")


def get_date_range():
    print("1. View the next 7 days\n2. Enter a custom date range")
    while True:
        user_input = input("Select an option: ").strip()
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
    """Return a new date range when requested, or None to exit."""
    finders = {
        "2": find_closest_asteroid,
        "3": find_largest_asteroid,
        "4": find_fastest_asteroid,
    }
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
        elif user_input in finders:
            result = finders[user_input](asteroids)
            display_asteroids([result] if result is not None else [])
        elif user_input == "5":
            hazardous = filter_hazardous_asteroids(asteroids)
            if hazardous:
                display_asteroids(hazardous)
            else:
                print("No potentially hazardous asteroids found in the available records.")
        elif user_input == "6":
            sort_by, descending = get_sort_options()
            display_asteroids(sort_asteroids(asteroids, sort_by, descending))
        elif user_input == "7":
            return get_date_range()
        elif user_input == "8":
            return None
        else:
            print("Choose a number from 1 to 8.")
