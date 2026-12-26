"""Exercise the real menu, parser, and request handling with simulated input and HTTP."""

from unittest.mock import Mock, patch

import pytest
import requests

import main


def record(name, day, distance, diameter, speed, hazardous=False):
    return {
        "name": name,
        "is_potentially_hazardous_asteroid": hazardous,
        "estimated_diameter": {
            "meters": {"estimated_diameter_min": 1, "estimated_diameter_max": diameter}
        },
        "close_approach_data": [{
            "orbiting_body": "Earth",
            "close_approach_date": day,
            "miss_distance": {"kilometers": str(distance)},
            "relative_velocity": {"kilometers_per_hour": str(speed)},
        }],
    }


def response_for(day):
    response = Mock()
    response.json.return_value = {
        "near_earth_objects": {
            day: [
                record("Near", day, 1000, 20, 30),
                record("Large", day, 2000, 50, 20, hazardous=True),
                record("Fast", day, 3000, 10, 40),
            ]
        }
    }
    return response


@pytest.fixture
def nasa(monkeypatch):
    monkeypatch.setenv("NASA_API_KEY", "test-key")
    monkeypatch.setattr(main, "load_dotenv", lambda: None)
    monkeypatch.setattr(main, "default_date_range", lambda: ("2026-12-25", "2026-12-31"))
    with patch("nasa_api.requests.get") as get:
        get.return_value = response_for("2026-12-25")
        yield get


def test_menu_reuses_the_feed_for_display_search_filter_and_sort(nasa, capsys):
    # Sort by velocity, descending, after exercising the five display choices.
    choices = ["1", "2", "3", "4", "5", "6", "3", "2", "8"]
    with patch("builtins.input", side_effect=choices):
        assert main.main() == 0

    nasa.assert_called_once()
    output = capsys.readouterr().out
    names = [
        line.removeprefix("Asteroid: ")
        for line in output.splitlines()
        if line.startswith("Asteroid: ")
    ]
    assert names == [
        "Near", "Large", "Fast",  # All
        "Near", "Large", "Fast",  # Closest, largest, fastest
        "Large",                  # Potentially hazardous
        "Fast", "Near", "Large",  # Sorted
    ]
    assert "Miss Distance: 1,000.00 km" in output


def test_change_dates_retries_invalid_input_and_loads_new_data(nasa, capsys):
    day = "2020-02-29"
    nasa.side_effect = [response_for("2026-12-25"), response_for(day)]
    choices = ["7", "2", "2020-02-30", day, "2", day, day, "1", "8"]
    with patch("builtins.input", side_effect=choices):
        assert main.main() == 0

    assert nasa.call_count == 2
    params = nasa.call_args.kwargs["params"]
    assert params["start_date"] == params["end_date"] == day
    output = capsys.readouterr().out
    assert "Invalid date range" in output
    assert f"Approach Date: {day}" in output


def test_failed_date_change_keeps_loaded_records(nasa, capsys):
    nasa.side_effect = [response_for("2026-12-25"), requests.exceptions.ReadTimeout()]
    with patch("builtins.input", side_effect=["7", "2", "2020-01-01", "2020-01-02", "2", "8"]):
        assert main.main() == 0

    output = capsys.readouterr()
    assert "too long" in output.err
    assert "Keeping the previous date range." in output.out
    assert "Approach Date: 2026-12-25" in output.out


def test_startup_failure_exits_before_menu(nasa, capsys):
    nasa.side_effect = requests.exceptions.ConnectionError()
    with patch("builtins.input", side_effect=AssertionError("Unexpected menu prompt")) as prompt:
        assert main.main() == 1
    prompt.assert_not_called()
    assert "Unable to connect" in capsys.readouterr().err
