# ORBITAL

A Python command-line app that retrieves near-Earth asteroid data from NASA's NeoWs API.

## Setup on Windows

1. Install Python 3.11 or newer. ORBITAL has been tested with Python 3.13.
2. From the project folder, create a virtual environment and install the dependencies in PowerShell.

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Create a `.env` file in the project folder and add your NASA API key:

   ```text
   NASA_API_KEY=your_api_key
   ```

   Get a key at [api.nasa.gov](https://api.nasa.gov/).

   Keep `.env` private. Git ignores this file.

## Run

Run ORBITAL with the project's Python interpreter. This works even when PowerShell blocks activation scripts.

```powershell
.\.venv\Scripts\python.exe main.py
```

The app loads the next seven days of asteroid data by default. Use the terminal menu to view all asteroids, find the closest, largest, or fastest, filter potentially hazardous objects, sort results, or choose another date range.

For each asteroid, ORBITAL matches Earth encounters to the feed date. If several valid encounters match, it shows the closest one's miss distance and relative velocity. Records without a valid match are skipped.

The largest-asteroid comparison uses the upper end of each estimated diameter range. NASA's potentially hazardous classification does not predict an impact.

## Project structure

| File | Responsibility |
| --- | --- |
| `main.py` | Loads configuration, starts the CLI, and keeps the current results if a new request fails. |
| `nasa_api.py` | Requests the NeoWs feed and handles request errors without displaying the API key. |
| `asteroids.py` | Validates dates, parses encounters, and compares, filters, and sorts asteroids. |
| `menu.py` | Reads terminal input and displays results. |

Run `main.py` to launch the app. Importing the other modules does not load `.env`, contact NASA, or start an interactive prompt.

## Run the tests

The pytest suite uses synthetic encounters and simulated requests. It runs offline without a NASA API key.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```
