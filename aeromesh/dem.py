"""Digital elevation model retrieval from OpenTopography."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from io import StringIO

import numpy as np
import requests

from .config import NODATA_THRESHOLD

logger = logging.getLogger(__name__)

OPENTOPOGRAPHY_URL = "https://portal.opentopography.org/API/globaldem"


@dataclass(frozen=True)
class DemGrid:
    """An elevation grid plus the coordinates of each cell."""

    ncols: int
    nrows: int
    elevation_matrix: np.ndarray
    grid_lats: np.ndarray
    grid_lons: np.ndarray


def _parse_aaigrid_header(lines: list[str]) -> dict[str, str]:
    header: dict[str, str] = {}
    for line in lines[:6]:
        key, val = line.split()[:2]
        header[key.lower()] = val
    return header


def fetch_dem(
    lon_min: float,
    lat_min: float,
    lon_max: float,
    lat_max: float,
    api_key: str,
    timeout: float = 60,
    retries: int = 2,
) -> DemGrid:
    """Download an SRTMGL3 elevation grid for the given bounding box.

    NODATA cells are masked to 0 so they never poison interpolation later.
    """
    params = {
        "demtype": "SRTMGL3",
        "south": lat_min,
        "north": lat_max,
        "west": lon_min,
        "east": lon_max,
        "outputFormat": "AAIGrid",
        "API_Key": api_key,
    }

    response: requests.Response | None = None
    last_error: Exception | None = None
    for attempt in range(1, retries + 2):
        try:
            response = requests.get(OPENTOPOGRAPHY_URL, params=params, timeout=timeout)
            response.raise_for_status()
            if not response.text.strip().lower().startswith("ncols"):
                raise ValueError(f"Unexpected DEM response: {response.text[:150]}")
            break
        except (requests.RequestException, ValueError) as e:
            last_error = e
            response = None
            logger.warning("DEM fetch attempt %d failed (%s); retrying...", attempt, e)
            time.sleep(2 * attempt)

    if response is None:
        raise ValueError(f"DEM download failed after retries: {last_error}")

    lines = response.text.splitlines()
    header = _parse_aaigrid_header(lines)

    ncols = int(header["ncols"])
    nrows = int(header["nrows"])
    xllcorner = float(header["xllcorner"])
    yllcorner = float(header["yllcorner"])
    cellsize = float(header["cellsize"])

    data_block = "\n".join(lines[6:])
    elev_flat = np.loadtxt(StringIO(data_block)).ravel()
    elevation_matrix = np.flipud(elev_flat.reshape((nrows, ncols)))

    # Mask NODATA (e.g. -9999) without clobbering legitimate low/negative
    # elevations (Death Valley, below-sea-level terrain, etc).
    elevation_matrix = np.where(elevation_matrix < NODATA_THRESHOLD, 0.0, elevation_matrix)

    grid_lats = yllcorner + cellsize * np.arange(nrows)
    grid_lons = xllcorner + cellsize * np.arange(ncols)

    return DemGrid(
        ncols=ncols,
        nrows=nrows,
        elevation_matrix=elevation_matrix,
        grid_lats=grid_lats,
        grid_lons=grid_lons,
    )
