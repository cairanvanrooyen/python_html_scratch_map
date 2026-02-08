"""
Digital Scratch Map Generator
=============================
Generates a monochrome world map with visited countries revealed in colour.
Each visited country is filled with a unique colour (no two adjacent countries
share a colour), labelled with the country name, and marked with small dots
for each city visited.

Usage:
    1. Edit cities.json to add/remove cities you've visited
    2. Run: python generate_map.py
    3. Open scratch_map.html in your browser (or host on your site)
"""

import json
import math
import os

import plotly.graph_objects as go
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

from country_data import ISO2_TO_ISO3, ADJACENCY, DISPLAY_NAMES, PALETTE


# ── helpers ──────────────────────────────────────────────────────────────────

def load_cities(filepath: str) -> list[str]:
    """Load the list of visited cities from a JSON file."""
    with open(filepath, "r") as f:
        return json.load(f)


def load_cache(filepath: str) -> dict:
    """Load the geocode cache (speeds up repeat runs)."""
    if os.path.exists(filepath):
        with open(filepath, "r") as f:
            return json.load(f)
    return {}


def save_cache(filepath: str, cache: dict) -> None:
    """Persist the geocode cache to disk."""
    with open(filepath, "w") as f:
        json.dump(cache, f, indent=2)


# ── geocoding ────────────────────────────────────────────────────────────────

def _make_geocoder():
    """Create a rate-limited Nominatim geocoder."""
    geolocator = Nominatim(user_agent="digital_scratch_map", timeout=10)
    geocode_fn = RateLimiter(
        geolocator.geocode,
        min_delay_seconds=1.5,
        max_retries=3,
        error_wait_seconds=2.0,
    )
    return geocode_fn


def geocode_cities(cities: list[str], cache: dict) -> list[dict]:
    """
    Geocode a list of 'City, Country' strings.
    Returns a list of dicts with name, lat, lon, country, and ISO codes.
    Results are cached so subsequent runs are instant.
    """
    geocode_fn = _make_geocoder()
    results = []

    for city in cities:
        if city in cache:
            print(f"  (cached) {city}")
            results.append(cache[city])
            continue

        print(f"Geocoding: {city}...")
        location = geocode_fn(city, addressdetails=True)
        if location:
            addr = location.raw.get("address", {})
            cc2 = addr.get("country_code", "").upper()
            entry = {
                "name": city,
                "lat": location.latitude,
                "lon": location.longitude,
                "country": addr.get("country", city.split(",")[-1].strip()),
                "country_code_iso2": cc2,
                "country_code_iso3": ISO2_TO_ISO3.get(cc2, ""),
            }
            results.append(entry)
            cache[city] = entry
        else:
            print(f"  WARNING: Could not find coordinates for '{city}', skipping.")

    return results


def geocode_countries(country_names: list[str], cache: dict) -> dict:
    """
    Geocode country names to get centroids and bounding boxes.
    Returns {country_name: {lat, lon, boundingbox}}.
    """
    geocode_fn = _make_geocoder()
    results = {}

    for name in country_names:
        cache_key = f"__country__{name}"
        if cache_key in cache:
            print(f"  (cached) {name}")
            results[name] = cache[cache_key]
            continue

        print(f"Geocoding country: {name}...")
        loc = geocode_fn(name, exactly_one=True)
        if loc:
            bb = loc.raw.get("boundingbox", [])
            entry = {
                "lat": loc.latitude,
                "lon": loc.longitude,
                "boundingbox": [float(x) for x in bb] if bb else [],
            }
            results[name] = entry
            cache[cache_key] = entry
        else:
            print(f"  WARNING: Could not geocode country '{name}'.")

    return results


# ── graph colouring ──────────────────────────────────────────────────────────

def graph_color(visited_iso3: list[str], adjacency: dict, palette: list[str]) -> dict:
    """
    Greedy graph colouring: assign colours from the palette so that no two
    adjacent *visited* countries share the same colour.
    """
    colours: dict[str, str] = {}
    for iso3 in visited_iso3:
        neighbours = adjacency.get(iso3, set())
        used = {colours[n] for n in neighbours if n in colours}
        for colour in palette:
            if colour not in used:
                colours[iso3] = colour
                break
        else:
            colours[iso3] = palette[0]  # fallback
    return colours


# ── font sizing ──────────────────────────────────────────────────────────────

def compute_font_size(boundingbox: list[float]) -> int:
    """
    Estimate an appropriate font size for a country label from its bounding box.
    [south_lat, north_lat, west_lon, east_lon]
    """
    if not boundingbox or len(boundingbox) < 4:
        return 8
    south, north, west, east = boundingbox
    lat_range = abs(north - south)
    lon_range = abs(east - west)
    extent = math.sqrt(max(lat_range * lon_range, 1))
    return max(7, min(20, int(math.sqrt(extent) * 3.5)))


# ── map building ─────────────────────────────────────────────────────────────

def build_map(
    city_locations: list[dict],
    country_info: dict,
    country_colours: dict,
    output_path: str,
) -> None:
    """
    Build a monochrome world map with:
    - visited countries filled in colour (choropleth)
    - country names placed at centroids
    - small dots for each visited city
    """
    fig = go.Figure()

    # ── Choropleth: visited countries in colour ──
    iso3_codes = list(country_colours.keys())
    colours_list = [country_colours[c] for c in iso3_codes]

    if iso3_codes:
        n = len(iso3_codes)
        # Build a discrete colour scale — one flat band per country
        colorscale = []
        for i in range(n):
            low = i / n
            high = (i + 1) / n
            colorscale.append([low, colours_list[i]])
            colorscale.append([high, colours_list[i]])

        fig.add_trace(
            go.Choropleth(
                locations=iso3_codes,
                z=list(range(n)),
                colorscale=colorscale,
                showscale=False,
                marker_line_color="#999999",
                marker_line_width=0.5,
                hoverinfo="none",
            )
        )

    # ── Country name labels ──
    for iso3, info in country_info.items():
        if iso3 not in country_colours:
            continue
        display_name = info.get("display_name", iso3)
        font_size = compute_font_size(info.get("boundingbox", []))

        fig.add_trace(
            go.Scattergeo(
                lat=[info["lat"]],
                lon=[info["lon"]],
                text=[display_name],
                mode="text",
                textfont=dict(
                    size=font_size,
                    color="#333333",
                    family="Inter, Arial, sans-serif",
                ),
                hoverinfo="skip",
                showlegend=False,
            )
        )

    # ── City dots (small, no labels) ──
    fig.add_trace(
        go.Scattergeo(
            lat=[c["lat"] for c in city_locations],
            lon=[c["lon"] for c in city_locations],
            text=[c["name"] for c in city_locations],
            mode="markers",
            marker=dict(
                size=4,
                color="#222222",
                line=dict(width=0.5, color="#ffffff"),
                symbol="circle",
            ),
            hoverinfo="text",
            showlegend=False,
        )
    )

    # ── Layout (monochrome base, no title) ──
    fig.update_layout(
        geo=dict(
            showframe=False,
            showcoastlines=True,
            coastlinecolor="#888888",
            coastlinewidth=0.8,
            showland=True,
            landcolor="#d4d4d4",
            showocean=True,
            oceancolor="#ffffff",
            showlakes=False,
            showcountries=True,
            countrycolor="#cccccc",
            countrywidth=0.5,
            projection_type="natural earth",
            bgcolor="#ffffff",
        ),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        margin=dict(l=0, r=0, t=0, b=0),
        showlegend=False,
        height=620,
    )

    # ── Save ──
    fig.write_html(
        output_path,
        include_plotlyjs="cdn",
        full_html=True,
        config={
            "scrollZoom": True,
            "displayModeBar": False,
        },
    )
    print(f"\nMap saved to: {output_path}")


# ── main ─────────────────────────────────────────────────────────────────────

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    cities_file = os.path.join(script_dir, "cities.json")
    cache_file = os.path.join(script_dir, ".geocache.json")
    output_file = os.path.join(script_dir, "scratch_map.html")

    # 1. Load cities
    cities = load_cities(cities_file)
    print(f"Loaded {len(cities)} cities from {cities_file}\n")

    # 2. Geocode cities (with caching)
    cache = load_cache(cache_file)
    city_locations = geocode_cities(cities, cache)
    save_cache(cache_file, cache)

    print(f"\nSuccessfully geocoded {len(city_locations)} / {len(cities)} cities.")

    # 3. Determine visited countries (ISO-3 → country name)
    visited: dict[str, str] = {}
    for loc in city_locations:
        iso3 = loc.get("country_code_iso3")
        if iso3:
            visited[iso3] = loc["country"]

    print(f"Visited {len(visited)} countries: {', '.join(visited.values())}\n")

    # 4. Geocode countries (centroids + bounding boxes for labels)
    country_names = list(set(visited.values()))
    country_geo = geocode_countries(country_names, cache)
    save_cache(cache_file, cache)

    # Build country_info keyed by ISO-3
    country_info: dict[str, dict] = {}
    for iso3, name in visited.items():
        if name in country_geo:
            info = country_geo[name].copy()
            info["display_name"] = DISPLAY_NAMES.get(name, name)
            country_info[iso3] = info

    # 5. Graph-colour the visited countries
    country_colours = graph_color(list(visited.keys()), ADJACENCY, PALETTE)

    # 6. Build and save the map
    build_map(city_locations, country_info, country_colours, output_file)


if __name__ == "__main__":
    main()
