"""Building extrusion from OpenStreetMap footprints."""

from __future__ import annotations

import logging
import warnings

import numpy as np
import pandas as pd
import trimesh
from scipy.interpolate import RegularGridInterpolator
from shapely.geometry import Polygon

# Only silence the specific warning categories osmnx/geopandas are known to
# spam, rather than hiding every warning in the process. Must run before
# osmnx is imported, since it can warn at import time.
warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=UserWarning, module="osmnx")

import osmnx as ox  # noqa: E402 (import after warning filters are set)

logger = logging.getLogger(__name__)

DEFAULT_BUILDING_HEIGHT_M = 8.0
LEVEL_HEIGHT_M = 3.5
CHUNK_SIZE = 250
OSM_TAGS = {"building": True, "aeroway": ["hangar", "terminal"], "man_made": True}


def _parse_building_height_m(row: pd.Series) -> float:
    """Best-effort building height in meters from OSM tags, falling back
    to a generic default when no usable height/levels tag is present."""
    if "height" in row and pd.notnull(row["height"]):
        cleaned = "".join(c for c in str(row["height"]) if c.isdigit() or c == ".")
        if cleaned.count(".") <= 1 and cleaned not in ("", "."):
            return float(cleaned)
    if "building:levels" in row and pd.notnull(row["building:levels"]):
        return float(row["building:levels"]) * LEVEL_HEIGHT_M
    return DEFAULT_BUILDING_HEIGHT_M


def build_city_mesh(
    lon_min: float,
    lat_min: float,
    lon_max: float,
    lat_max: float,
    interp: RegularGridInterpolator,
    scale_x: float,
    scale_y: float,
    scale_z: float,
    z_floor: float,
) -> trimesh.Trimesh:
    """Query OSM building footprints in the bounding box and extrude each
    to its real-world height, placed on the interpolated terrain surface."""
    try:
        gdf = ox.features_from_bbox(bbox=(lon_min, lat_min, lon_max, lat_max), tags=OSM_TAGS)
    except Exception as e:
        logger.warning("OSM fetch failed: %s", e)
        return trimesh.Trimesh()

    if gdf.empty:
        return trimesh.Trimesh()

    building_meshes = []
    skipped = 0
    for _, row in gdf.iterrows():
        geom = row.geometry
        polygons = [geom] if isinstance(geom, Polygon) else getattr(geom, "geoms", [])

        for poly in polygons:
            if not isinstance(poly, Polygon) or not poly.is_valid or poly.exterior is None:
                skipped += 1
                continue
            try:
                x_coords, y_coords = poly.exterior.coords.xy
                pts = np.column_stack(
                    (
                        (np.array(x_coords) - lon_min) * scale_x,
                        (np.array(y_coords) - lat_min) * scale_y,
                    )
                )
                ground_z = interp([[poly.centroid.y, poly.centroid.x]])[0] * scale_z
                height_m = _parse_building_height_m(row)

                building_mesh = trimesh.creation.extrude_polygon(Polygon(pts), height=height_m * scale_z)
                building_mesh.apply_translation([0, 0, ground_z + z_floor])
                building_meshes.append(building_mesh)
            except Exception:
                skipped += 1
                continue

    if skipped:
        logger.info("Skipped %d malformed/unbuildable building footprints.", skipped)

    if not building_meshes:
        return trimesh.Trimesh()

    city_chunks = [
        trimesh.util.concatenate(building_meshes[i : i + CHUNK_SIZE])
        for i in range(0, len(building_meshes), CHUNK_SIZE)
    ]
    return trimesh.util.concatenate(city_chunks)
