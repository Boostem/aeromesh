"""Print-bed base plate and build-volume fit checking."""

from __future__ import annotations

import logging

import trimesh

logger = logging.getLogger(__name__)


def build_base_plate(
    width_x_mm: float,
    width_y_mm: float,
    base_thickness_mm: float,
    base_margin_mm: float,
) -> trimesh.Trimesh:
    """A flat rectangular plinth sitting on the print bed (z=0 to
    base_thickness_mm) that the terrain/buildings/pylons sit on top of.
    Gives the model a stable footprint and first-layer adhesion area."""
    plate_w = width_x_mm + 2 * base_margin_mm
    plate_d = width_y_mm + 2 * base_margin_mm
    plate = trimesh.creation.box([plate_w, plate_d, base_thickness_mm])
    # trimesh boxes are centered at the origin; shift so it spans
    # x:[-margin, width_x+margin], y:[-margin, width_y+margin], z:[0, thickness]
    plate.apply_translation([width_x_mm / 2, width_y_mm / 2, base_thickness_mm / 2])
    return plate


def check_bambu_bed_fit(width_x_mm: float, width_y_mm: float, height_z_mm: float, bed_size_mm: float) -> bool:
    """Log whether the model fits the given build volume. Returns whether it fits."""
    fits = width_x_mm <= bed_size_mm and width_y_mm <= bed_size_mm and height_z_mm <= bed_size_mm
    if not fits:
        logger.warning(
            "Model footprint is %.0f x %.0f x %.0f mm, which exceeds the %.0f mm "
            "Bambu Lab build volume you specified. Reduce --target-width or "
            "increase --bed-size.",
            width_x_mm, width_y_mm, height_z_mm, bed_size_mm,
        )
    else:
        logger.info(
            "Model footprint %.0f x %.0f x %.0f mm fits within the %.0f mm Bambu Lab build volume.",
            width_x_mm, width_y_mm, height_z_mm, bed_size_mm,
        )
    return fits
