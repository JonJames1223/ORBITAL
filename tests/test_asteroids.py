import os
from unittest.mock import patch

import pytest
import requests

# Keep the test suite independent of local credentials.
with patch("dotenv.load_dotenv"), patch.dict(os.environ, NASA_API_KEY="test-key"):
    import main


DAY = "2026-12-25"


def approach(distance, velocity, day=DAY, body="Earth"):
    return {
        "close_approach_date": day,
        "orbiting_body": body,
        "miss_distance": {"kilometers": str(distance)},
        "relative_velocity": {"kilometers_per_hour": str(velocity)},
    }


def asteroid(*approaches):
    return {
        "name": "Example",
        "is_potentially_hazardous_asteroid": False,
        "estimated_diameter": {
            "meters": {"estimated_diameter_min": 10, "estimated_diameter_max": 20}
        },
        "close_approach_data": list(approaches),
    }


def feed(*records):
    return {"near_earth_objects": {DAY: list(records)}}


def test_uses_earth_encounter_on_feed_date():
    record = asteroid(
        approach(1000, 900, day="2026-12-24"),
        approach(2000, 800, body="Mars"),
        approach(8000, 300),
    )
    result = main.parse_asteroids(feed(record))
    assert result == [{
        "name": "Example",
        "date": DAY,
        "hazardous": False,
        "diameter_min_m": 10.0,
        "diameter_max_m": 20.0,
        "miss_distance_km": 8000.0,
        "velocity_kmh": 300.0,
    }]


def test_closest_matching_encounter_keeps_its_own_velocity():
    record = asteroid(approach(10000, 900), approach(8000, 300), approach(9500, 100))
    result = main.parse_asteroids(feed(record))
    assert len(result) == 1
    assert result[0]["miss_distance_km"] == 8000
    assert result[0]["velocity_kmh"] == 300


@pytest.mark.parametrize("invalid", [
    None,
    {},
    approach("NaN", 100),
    approach(100, -1),
    approach(100, 200, day="2026-12-24"),
    approach(100, 200, body="Venus"),
])
def test_invalid_entry_does_not_hide_a_valid_encounter(invalid):
    record = asteroid(invalid, approach(550, 420))
    result = main.parse_asteroids(feed(record))
    assert result[0]["miss_distance_km"] == 550


def test_skips_unmatched_records_and_reports_count(capsys):
    record = asteroid(approach(1, 2, body="Mars"))
    result = main.parse_asteroids(feed(record, asteroid(), asteroid(approach(3, 4))))
    assert len(result) == 1
    assert result[0]["miss_distance_km"] == 3
    assert "skipped: 2" in capsys.readouterr().err


def test_all_unmatched_records_are_an_error():
    with pytest.raises(main.OrbitalError):
        main.parse_asteroids(feed(asteroid(approach(10, 20, body="Mars"))))


def test_empty_feed_is_valid():
    assert main.parse_asteroids(feed()) == []


def test_same_asteroid_on_two_dates_uses_each_days_encounter():
    tomorrow = "2026-12-26"
    record = asteroid(approach(100, 20), approach(250, 40, day=tomorrow))
    data = {"near_earth_objects": {DAY: [record], tomorrow: [record]}}
    result = main.parse_asteroids(data)
    assert [(row["date"], row["miss_distance_km"]) for row in result] == [
        (DAY, 100), (tomorrow, 250)
    ]


@pytest.mark.parametrize("end", [DAY, "2026-12-31"])
def test_valid_date_ranges(end):
    main.validate_date_range(DAY, end)


@pytest.mark.parametrize("end", ["20261225", "2026-02-30", "2026-12-24", "2027-01-01"])
def test_invalid_date_ranges(end):
    with pytest.raises(ValueError):
        main.validate_date_range(DAY, end)


@pytest.fixture
def rows():
    return [
        dict(date="2026-12-26", miss_distance_km=100, diameter_max_m=8,
             velocity_kmh=20, hazardous=False),
        dict(date=DAY, miss_distance_km=300, diameter_max_m=5,
             velocity_kmh=70, hazardous=True),
        dict(date="2026-12-27", miss_distance_km=200, diameter_max_m=10,
             velocity_kmh=10, hazardous=False),
    ]


def test_find_and_filter_return_whole_records(rows):
    assert main.find_closest_asteroid(rows) == rows[0]
    assert main.find_largest_asteroid(rows) == rows[2]
    assert main.find_fastest_asteroid(rows) == rows[1]
    assert main.filter_hazardous_asteroids(rows) == [rows[1]]


def test_empty_results():
    assert main.find_closest_asteroid([]) is None
    assert main.find_largest_asteroid([]) is None
    assert main.find_fastest_asteroid([]) is None
    assert main.filter_hazardous_asteroids([]) == []
    assert main.sort_asteroids([], "distance") == []


@pytest.mark.parametrize("field, order", [
    ("distance", [0, 2, 1]),
    ("diameter", [1, 0, 2]),
    ("velocity", [2, 0, 1]),
    ("date", [1, 0, 2]),
])
def test_sorting_in_both_directions_preserves_input(rows, field, order):
    original = rows.copy()
    ascending = [original[index] for index in order]
    assert main.sort_asteroids(rows, field) == ascending
    assert main.sort_asteroids(rows, field, descending=True) == ascending[::-1]
    assert rows == original


def test_missing_key_prevents_request(monkeypatch):
    monkeypatch.setattr(main, "API_KEY", "")
    with patch("main.requests.get") as get:
        with pytest.raises(main.OrbitalError, match="NASA_API_KEY"):
            main.fetch_asteroids(DAY, DAY)
        get.assert_not_called()


@pytest.mark.parametrize("error, message", [
    (requests.exceptions.ConnectTimeout, "too long"),
    (requests.exceptions.ConnectionError, "Unable to connect"),
])
def test_network_errors_hide_sensitive_details(error, message, capsys):
    with patch("main.requests.get", side_effect=error("api_key=test-key")):
        assert main.load_asteroids(DAY, DAY) is None
    output = capsys.readouterr()
    assert message in output.err
    assert "test-key" not in output.err + output.out
