# AeroMesh: Flight Telemetry to 3D Assembly

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

A Python geospatial pipeline that transforms 2D aviation track logs (ForeFlight KMLs) into physical, multi-color 3D printable models.

<img width="10240" height="5400" alt="new render1" src="https://github.com/user-attachments/assets/bfe4687f-f310-4ae0-bade-fc688c952c76" />

## The Concept

Looking at a 2D line on an iPad screen doesn't capture altitude changes or the physical scale of the terrain you are flying over. Generating 3D prints from GPS tracks usually involves heavy manual CAD work, slicing solid blocks of plastic, and tedious hand-painting.

AeroMesh automates this. It reads a flight log, downloads the real-world Earth below it, extrudes the city skyline, engineers its own intermittent support pylons based on true AGL (Altitude Above Ground Level), and bakes AMS colors directly into a `.3mf` file.

You drag it into a slicer, assign your spools, and print.

## How It Works

1. **Coordinate normalization** — parses WGS84 (lat/lon/alt) telemetry and frames a bounding box, mapping the spherical Earth to a flat Cartesian plane in millimeters.
2. **Topography (DEM)** — hits the OpenTopography API (SRTMGL3) to download a 90m-resolution digital elevation model of the flight area.
3. **The skyline** — uses `osmnx` to query OpenStreetMap building footprints and extrudes them to their real-world structural heights.
4. **Intermittent pylons** — instead of relying on slicer-generated supports, calculates exact AGL using SciPy's `RegularGridInterpolator` and drops support cylinders directly to the terrain.
5. **Memory management** — downsamples dense tracks and chunks mesh concatenation to avoid OOM crashes on large urban flights.
6. **3MF export** — bakes RGBA colors (grey terrain, white buildings, black pylons, orange track) directly into a master `.3mf` container.

---

## Quickstart

### 1. Prerequisites

You need a free OpenTopography API key to fetch elevation data:

* Go to [OpenTopography](https://portal.opentopography.org/login) and create a free account.
* Navigate to "My Account" -> "MyOpenTopo Authorizations and Quotas" and request an API key.

### 2. Installation

```bash
git clone git@github.com:boostem/aeromesh.git
cd aeromesh
python -m venv .venv && source .venv/bin/activate
pip install -e .
```

This installs the `aeromesh` package along with its geospatial dependencies (`trimesh`, `osmnx`, `geopandas`, `shapely`, `scipy`, etc.).

### 3. Usage

Run it as a module, pointing at your `.kml` flight log and passing your API key:

```bash
python -m aeromesh path/to/your/flight.kml --api-key "YOUR_API_KEY_HERE"
```

Installing the package also provides an `aeromesh` console script, which is equivalent:

```bash
aeromesh path/to/your/flight.kml --api-key "YOUR_API_KEY_HERE"
```

You can also set `OPENTOPO_API_KEY` in your environment instead of passing `--api-key` on every run.

**Optional arguments:**

| Flag | Description | Default |
|---|---|---|
| `--target-width` | Model width in mm | `150` |
| `--base-thickness` | Base plate thickness in mm | `4.0` |
| `--base-margin` | Base plate margin around terrain in mm | `6.0` |
| `--bed-size` | Printer bed size in mm, for the fit check (180 for A1 mini, 256 for X1C/P1S/A1) | `256.0` |
| `--no-base` | Skip generating the flat base plate | off |
| `-v`, `--verbose` | Enable debug-level logging | off |

Example with a custom size:

```bash
python -m aeromesh flight.kml --api-key "YOUR_KEY" --target-width 200 --bed-size 256
```

---

## Slicer Instructions (Bambu Studio / PrusaSlicer)

Because AeroMesh generates a `.3mf` assembly with embedded objects, setting up the multi-color print is frictionless.

1. **Import** — drag and drop the generated `_Assembly.3mf` into your slicer.
2. **Assign colors** — look at the "Objects" or "Process" tab. You'll see distinct parts (`1_Terrain`, `2_Buildings`, `3_Pylons`, `4_FlightPath`). Assign your AMS/MMU filaments to each.
3. **Supports** — depending on your printer's bridging capabilities, you may need to enable standard slicer supports for sections of the flight path that bridge between the engineered pylons.

---

## Development

Install with test dependencies and run the suite:

```bash
pip install -e ".[dev]"
pytest
```

The test suite runs fully offline — network calls to OpenTopography and OpenStreetMap are mocked — so it exercises the KML parsing, DEM processing, mesh generation, and CLI logic on every run without external dependencies.

### Package layout

```
aeromesh/
├── __main__.py     entry point for `python -m aeromesh`
├── cli.py          argument parsing and CLI wiring
├── config.py        pipeline configuration and constants
├── kml.py            KML track parsing
├── dem.py            OpenTopography DEM fetch
├── geo.py            geographic -> print-space scale factors
├── terrain.py        solid terrain mesh generation
├── buildings.py       OSM building extrusion
├── pylons.py          support pylons + flight path tube
├── plate.py           base plate + build-volume fit check
└── pipeline.py        end-to-end orchestration
```

## Contributing

The mesh generation and AGL math were built and tested against synthetic data; if you run your own flight logs through this and have photos of the physical results, or hit any physics/overhang issues, please open an issue or PR.
