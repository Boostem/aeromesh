"""Support pylon and flight-path tube generation."""

from __future__ import annotations

import logging

import numpy as np
import trimesh
from shapely.geometry import Point

logger = logging.getLogger(__name__)

DEFAULT_PYLON_RADIUS_MM = 0.8
DEFAULT_TUBE_RADIUS_MM = 0.6
DEFAULT_MAX_PYLONS = 40


def build_pylons_and_tube(
    path_points: np.ndarray,
    ground_z: np.ndarray,
    z_floor: float,
    pylon_radius: float = DEFAULT_PYLON_RADIUS_MM,
    tube_radius: float = DEFAULT_TUBE_RADIUS_MM,
    max_pylons: int = DEFAULT_MAX_PYLONS,
) -> tuple[trimesh.Trimesh, trimesh.Trimesh]:
    """Drop support cylinders from the flight path down to the terrain, and
    sweep a tube along the path itself. Returns ``(pylons, path_tube)``."""
    if len(path_points) < 2:
        raise ValueError("Need at least 2 flight-path points to build a track tube.")

    pylon_meshes = []
    step = max(1, len(path_points) // max_pylons)

    for i in range(0, len(path_points), step):
        p_top = path_points[i]
        height = p_top[2] - ground_z[i]
        if height > 0:
            pylon = trimesh.creation.cylinder(radius=pylon_radius, height=height)
            pylon.apply_translation([p_top[0], p_top[1], ground_z[i] + z_floor + (height / 2)])
            pylon_meshes.append(pylon)

    all_pylons = trimesh.util.concatenate(pylon_meshes) if pylon_meshes else trimesh.Trimesh()

    shifted_points = path_points.copy()
    shifted_points[:, 2] += z_floor
    circle_profile = Point(0, 0).buffer(tube_radius)

    try:
        path_tube = trimesh.creation.sweep_polygon(polygon=circle_profile, path=shifted_points)
    except Exception as e:
        logger.warning("sweep_polygon failed (%s); falling back to per-segment cylinders.", e)
        segments = [
            trimesh.creation.cylinder(radius=tube_radius, segment=[shifted_points[i], shifted_points[i + 1]])
            for i in range(len(shifted_points) - 1)
        ]
        path_tube = trimesh.util.concatenate(segments)

    return all_pylons, path_tube
