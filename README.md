# Digital Scratch Map 🗺️

A Python-powered digital scratch map that reveals the countries you've visited in colour on a clean, monochrome world map. Each visited country is filled with a unique colour (no adjacent countries share the same colour), labelled with the country name, and dotted with the cities you've been to. Generates a standalone HTML file you can host on your website or open locally.

Disclaimer: this was a fun side project that was coded almost entirely by Claude Opus 4.6 with some light manual editing. AI did all the heavy lifting. If you have any questions about how it works, feel free to ask!

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Plotly](https://img.shields.io/badge/Plotly-interactive-orange)
![License](https://img.shields.io/badge/License-MIT-green)

## Features

- **Country reveal** — visited countries are filled with colour on an otherwise monochrome map
- **Graph colouring** — no two adjacent visited countries share the same colour
- **Country labels** — country names appear at the centroid, sized proportionally to the country
- **City dots** — small markers for each visited city (hover for the city name)
- **Monochrome base** — unvisited countries remain clean grey/white with subtle borders
- **Interactive** — scroll to zoom, click and drag to pan
- **Automatic geocoding** — just type city names; coordinates and country info are looked up via OpenStreetMap
- **Geocode caching** — results are cached in `.geocache.json` so repeat runs are instant
- **Standalone HTML output** — single file, easy to embed or host anywhere
- **Lightweight** — uses Plotly via CDN so the output file stays small
- **Natural Earth projection** — the world looks the way you'd expect

## Preview

The generated map shows country outlines on a light grey background. Countries you've visited are filled in distinct colours with the country name displayed. Small dark dots mark each city you've been to.

## Project Structure

```
digital_scratch_map/
├── cities.json          # Your list of visited cities (edit this!)
├── generate_map.py      # Main script — builds the map
├── country_data.py      # Static data: ISO codes, borders, display names, palette
├── .geocache.json       # Auto-generated geocode cache (speeds up repeat runs)
├── scratch_map.html     # Generated output (don't edit — regenerated each run)
├── requirements.txt     # Python dependencies
└── README.md
```

## Prerequisites

- **Python 3.10+**
- **pip** (comes with Python)

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/digital_scratch_map.git
cd digital_scratch_map
```

### 2. Create a virtual environment (recommended)

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Add your cities

Edit `cities.json` with the cities you've visited. Use the format `"City, Country"`:

```json
[
    "London, United Kingdom",
    "Paris, France",
    "Tokyo, Japan",
    "Cape Town, South Africa",
    "Reykjavik, Iceland"
]
```

> **Tip:** Be as specific as you like — `"Lauterbrunnen, Switzerland"` works just as well as `"Berlin, Germany"`.

### 5. Generate the map

```bash
python generate_map.py
```

The script will:
1. Load cities from `cities.json`
2. Geocode each city (with caching — first run is slow, subsequent runs are instant)
3. Determine which countries you've visited
4. Geocode country centroids for label placement
5. Graph-colour the visited countries so no two neighbours share a colour
6. Generate `scratch_map.html`

```
Loaded 5 cities from cities.json

Geocoding: London, United Kingdom...
Geocoding: Paris, France...
Geocoding: Tokyo, Japan...
Geocoding: Cape Town, South Africa...
Geocoding: Reykjavik, Iceland...

Successfully geocoded 5 / 5 cities.
Visited 5 countries: United Kingdom, France, Japan, South Africa, Iceland

Map saved to: scratch_map.html
```

> **Note:** On the first run, geocoding ~20 cities takes about 30 seconds (rate-limited to respect OpenStreetMap's terms). After that, results are cached in `.geocache.json` and subsequent runs complete in under a second. If you add new cities, only the new ones are geocoded.

### 6. View the map

**Option A — Open directly:**

Just double-click `scratch_map.html` or open it in any browser.

**Option B — Serve locally with Python:**

```bash
python -m http.server 8000
```

Then open [http://localhost:8000/scratch_map.html](http://localhost:8000/scratch_map.html) in your browser.

> Press `Ctrl+C` to stop the server.

## Embedding on Your Website

The generated `scratch_map.html` is a fully self-contained HTML file. You can:

- **Host it directly** — upload `scratch_map.html` to your web server and link to it
- **Use an iframe** — embed it in an existing page:

```html
<iframe src="scratch_map.html" width="100%" height="650" frameborder="0"></iframe>
```

## Configuration

### Adjusting the country colour palette

The colours used for visited countries are defined in `country_data.py` in the `PALETTE` list. You can reorder or replace them:

```python
PALETTE = [
    "#B5EAD7",  # pastel mint
    "#FFDAC1",  # pastel peach
    "#C7CEEA",  # pastel periwinkle
    ...
]
```

The graph-colouring algorithm ensures no two adjacent visited countries ever share the same colour.

### Adjusting the base map colours

All base map colours are defined in `build_map()` in `generate_map.py`:

| Element             | Variable         | Default   |
|---------------------|-----------------|----------|
| Unvisited land      | `landcolor`      | `#f0f0f0` |
| Ocean               | `oceancolor`     | `#ffffff` |
| Coastlines          | `coastlinecolor` | `#888888` |
| Country borders     | `countrycolor`   | `#cccccc` |
| City dots           | `marker.color`   | `#222222` |
| Country name labels | `textfont.color` | `#333333` |

### Customising country display names

Nominatim sometimes returns official/local country names (e.g. "Deutschland", "Schweiz/Suisse/Svizzera/Svizra"). The `DISPLAY_NAMES` dict in `country_data.py` maps these to friendlier labels. Add your own overrides there.

### Changing the projection

Swap `projection_type` in `build_map()` for any [Plotly projection](https://plotly.com/python/map-projections/):

```python
projection_type="natural earth"   # default
projection_type="mercator"
projection_type="orthographic"    # globe view
projection_type="equirectangular"
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `Could not find coordinates for 'X'` | Check the city/country name spelling in `cities.json` |
| `GeocoderTimedOut` | The Nominatim service was slow — the script retries automatically (up to 3 times). If it persists, wait a moment and re-run. |
| `ModuleNotFoundError` | Make sure you've activated your venv and run `pip install -r requirements.txt` |
| Map looks empty | Ensure `cities.json` is valid JSON (trailing commas will cause errors) |
| Country name looks wrong | Add an override in `DISPLAY_NAMES` in `country_data.py` |
| Stale geocode data | Delete `.geocache.json` and re-run to force a fresh lookup |

## Dependencies

| Package | Purpose |
|---------|---------|
| [Plotly](https://plotly.com/python/) | Interactive map rendering & HTML export |
| [geopy](https://geopy.readthedocs.io/) | Geocoding city names → lat/lon via Nominatim |

## How It Works

1. **Load** — reads city names from `cities.json`
2. **Geocode cities** — calls OpenStreetMap's Nominatim API to get coordinates and country codes for each city (cached in `.geocache.json`)
3. **Identify countries** — determines visited countries from the geocoded city data
4. **Geocode countries** — looks up centroids and bounding boxes for label placement and font sizing
5. **Graph colour** — assigns colours from the palette using a greedy algorithm with adjacency data from `country_data.py`, ensuring no two neighbouring visited countries share a colour
6. **Render** — builds a Plotly choropleth (coloured countries) + Scattergeo (city dots and country labels)
7. **Export** — writes a standalone HTML file using Plotly's CDN for the JavaScript library

## License

MIT — do whatever you like with it.
