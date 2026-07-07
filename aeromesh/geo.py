"""Conversion from geographic degrees to print-space millimeters."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# Meters per degree of latitude, a standard spherical-Earth approximation.
METERS_PER_DEGREE = 111_000.0


@dataclass(frozen=True)
class ScaleFactors:
    """Per-axis degrees-to-millimeters scale factors and the resulting
    footprint of the terrain block (before any base-plate margin)."""

    scale_x: float
    scale_y: float
    scale_z: float
    width_x_mm: float
    width_y_mm: float


def compute_scale_factors(
    lon_min: float,
    lon_max: float,
    lat_min: float,
    lat_max: float,
    target_width_mm: float,
    z_scale_exaggeration: float,
) -> ScaleFactors:
    """Derive X/Y/Z scale factors that map the bounding box onto a model
    ``target_width_mm`` wide, preserving the real-world aspect ratio."""
    lat_dist = (lat_max - lat_min) * METERS_PER_DEGREE
    lon_dist = (lon_max - lon_min) * METERS_PER_DEGREE * np.cos(np.radians((lat_min + lat_max) / 2))

    scale_x = target_width_mm / (lon_max - lon_min)
    scale_y = (target_width_mm * (lat_dist / lon_dist)) / (lat_max - lat_min)
    scale_z = (target_width_mm / lon_dist) * z_scale_exaggeration

    width_x_mm = (lon_max - lon_min) * scale_x
    width_y_mm = (lat_max - lat_min) * scale_y

    return ScaleFactors(scale_x, scale_y, scale_z, width_x_mm, width_y_mm)
