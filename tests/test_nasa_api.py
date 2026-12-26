from unittest.mock import patch

import pytest
import requests

import main
import nasa_api
from asteroids import OrbitalError

DAY = "2026-12-25"


def test_missing_key_prevents_request(monkeypatch):
    monkeypatch.delenv("NASA_API_KEY", raising=False)
    with patch("nasa_api.requests.get") as get:
        with pytest.raises(OrbitalError, match="NASA_API_KEY"):
            nasa_api.fetch_asteroids(DAY, DAY)
        get.assert_not_called()


@pytest.mark.parametrize("error, message", [
    (requests.exceptions.ConnectTimeout, "too long"),
    (requests.exceptions.ConnectionError, "Unable to connect"),
])
def test_network_errors_hide_sensitive_details(error, message, capsys, monkeypatch):
    monkeypatch.setenv("NASA_API_KEY", "test-key")
    with patch("nasa_api.requests.get", side_effect=error("api_key=test-key")):
        assert main.load_asteroids(DAY, DAY) is None
    output = capsys.readouterr()
    assert message in output.err
    assert "test-key" not in output.err + output.out


@pytest.mark.parametrize("status, message", [
    (400, "date range"),
    (403, "denied access"),
    (429, "request limit"),
    (503, "server error"),
])
def test_http_errors_hide_the_request_url(status, message, monkeypatch):
    monkeypatch.setenv("NASA_API_KEY", "test-key")
    response = requests.Response()
    response.status_code = status
    response.url = "https://example.invalid/feed?api_key=test-key"
    with patch("nasa_api.requests.get", return_value=response):
        with pytest.raises(OrbitalError, match=message) as error:
            nasa_api.fetch_asteroids(DAY, DAY)

    assert "test-key" not in str(error.value)
    assert error.value.__context__ is None


def test_invalid_dates_are_rejected_before_request(monkeypatch):
    monkeypatch.setenv("NASA_API_KEY", "test-key")
    with patch("nasa_api.requests.get") as get:
        with pytest.raises(ValueError, match="7 days"):
            nasa_api.fetch_asteroids(DAY, "2027-01-01")
        get.assert_not_called()


def test_unreadable_response_is_reported(monkeypatch):
    monkeypatch.setenv("NASA_API_KEY", "test-key")
    with patch("nasa_api.requests.get") as get:
        get.return_value.json.side_effect = requests.exceptions.JSONDecodeError("Invalid", "", 0)
        with pytest.raises(OrbitalError, match="unreadable"):
            nasa_api.fetch_asteroids(DAY, DAY)
