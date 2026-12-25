# ORBITAL

A Python command-line app that retrieves near-Earth asteroid data from NASA's NeoWs API.

## Setup

1. Install Python 3.11 or newer.
2. Install the dependencies:

   ```powershell
   python -m pip install requests python-dotenv
   ```

3. Create a `.env` file in the project folder and add your NASA API key:

   ```text
   NASA_API_KEY=your_api_key
   ```

   Get a key at [api.nasa.gov](https://api.nasa.gov/).

## Run

```powershell
python main.py
```

The app loads the next seven days of asteroid data by default. Use the terminal menu to view all asteroids, find the closest, largest, or fastest, filter potentially hazardous objects, sort results, or choose another date range.

Keep `.env` private; it contains your API key and is excluded from Git.
