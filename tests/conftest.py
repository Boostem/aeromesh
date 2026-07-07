"""Shared fixtures for the aeromesh test suite."""

from __future__ import annotations

import numpy as np
import pytest


def make_gx_track_kml(points: list[tuple[float, float, float]]) -> str:
    """Build a minimal ForeFlight-style KML using <gx:coord> elements
    (one point per element, space-separated lon lat alt)."""
    coords = "\n".join(f"<gx:coord>{lon} {lat} {alt}</gx:coord>" for lon, lat, alt in points)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2" xmlns:gx="http://www.google.com/kml/ext/2.2">
  <Document>
    <Placemark>
      <gx:Track>
        {coords}
      </gx:Track>
    </Placemark>
  </Document>
</kml>
"""


def make_coordinates_kml(points: list[tuple[float, float, float]]) -> str:
    """Build a minimal KML using a single <coordinates> element
    (comma-separated lon,lat,alt tuples, whitespace-separated points)."""
    coords = " ".join(f"{lon},{lat},{alt}" for lon, lat, alt in points)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <Placemark>
      <LineString>
        <coordinates>{coords}</coordinates>
      </LineString>
    </Placemark>
  </Document>
</kml>
"""


def make_aaigrid_text(
    ncols: int = 4,
    nrows: int = 4,
    xllcorner: float = -122.50,
    yllcorner: float = 37.50,
    cellsize: float = 0.01,
    fill_value: float = 100.0,
    nodata_cells: list[tuple[int, int]] | None = None,
) -> str:
    """Build a synthetic AAIGrid (Arc/Info ASCII grid) response body, the
    format OpenTopography returns for outputFormat=AAIGrid."""
    matrix = np.full((nrows, ncols), fill_value, dtype=float)
    for row, col in nodata_cells or []:
        matrix[row, col] = -9999.0

    header = (
        f"ncols        {ncols}\n"
        f"nrows        {nrows}\n"
        f"xllcorner    {xllcorner}\n"
        f"yllcorner    {yllcorner}\n"
        f"cellsize     {cellsize}\n"
        f"NODATA_value -9999\n"
    )
    body = "\n".join(" ".join(str(v) for v in row) for row in matrix)
    return header + body + "\n"


@pytest.fixture
def sample_points() -> list[tuple[float, float, float]]:
    return [
        (-122.50, 37.50, 100.0),
        (-122.49, 37.51, 150.0),
        (-122.48, 37.52, 200.0),
        (-122.47, 37.53, 180.0),
        (-122.46, 37.54, 120.0),
    ]


@pytest.fixture
def sample_kml_path(tmp_path, sample_points):
    path = tmp_path / "flight.kml"
    path.write_text(make_gx_track_kml(sample_points))
    return str(path)
