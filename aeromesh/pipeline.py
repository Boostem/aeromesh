"""End-to-end orchestration: KML -> multi-color .3mf assembly."""

from __future__ import annotations

import logging
import os

import numpy as np
import trimesh
from scipy.interpolate import RegularGridInterpolator

from .buildings import build_city_mesh
from .config import PipelineConfig
from .dem import fetch_dem
from .geo import compute_scale_factors
from .kml import parse_kml_coordinates
from .plate import build_base_plate, check_bambu_bed_fit
from .pylons import build_pylons_and_tube
from .terrain import build_solid_terrain_mesh

logger = logging.getLogger(__name__)

TERRAIN_COLOR = (130, 130, 130, 255)
BUILDING_COLOR = (240, 240, 240, 255)
PYLON_COLOR = (30, 30, 30, 255)
FLIGHT_PATH_COLOR = (255, 100, 0, 255)
BASE_PLATE_COLOR = (60, 60, 60, 255)


def automate_flight_to_3d(config: PipelineConfig) -> str:
    """Run the full pipeline and write a ``<flight_name>_Assembly.3mf`` file.

    Returns the path to the exported file.
    """
    if not os.path.isfile(config.kml_path):
        raise ValueError(f"KML file not found: {config.kml_path}")

    logger.info("Step 1: Parsing KML (%s) and auto-detecting bounding box...", config.kml_path)
    flight_path = parse_kml_coordinates(config.kml_path, config.max_points)
    lons, lats, alts_m = flight_path[:, 0], flight_path[:, 1], flight_path[:, 2]

    lon_min, lon_max = lons.min() - config.padding_deg, lons.max() + config.padding_deg
    lat_min, lat_max = lats.min() - config.padding_deg, lats.max() + config.padding_deg

    logger.info("Step 2: Fetching real Earth DEM from OpenTopography (SRTMGL3)...")
    dem = fetch_dem(lon_min, lat_min, lon_max, lat_max, config.api_key)

    logger.info("Step 3: Calculating geographic scale ratios...")
    scale = compute_scale_factors(
        lon_min, lon_max, lat_min, lat_max, config.target_width_mm, config.z_scale_exaggeration
    )

    z_floor = config.base_thickness_mm if config.add_base else 0.0

    logger.info("Step 4: Generating solid 3D terrain block...")
    terrain_mesh = build_solid_terrain_mesh(dem, lon_min, lat_min, scale.scale_x, scale.scale_y, scale.scale_z, z_floor)

    logger.info("Step 5: Interpolating ground altitudes...")
    interp = RegularGridInterpolator(
        (dem.grid_lats, dem.grid_lons), dem.elevation_matrix, bounds_error=False, fill_value=0
    )
    ground_z = interp(np.column_stack((lats, lons))) * scale.scale_z
    path_points = np.column_stack(
        ((lons - lon_min) * scale.scale_x, (lats - lat_min) * scale.scale_y, alts_m * scale.scale_z)
    )

    logger.info("Step 6: Fetching OpenStreetMap building data...")
    city_mesh = build_city_mesh(
        lon_min, lat_min, lon_max, lat_max, interp, scale.scale_x, scale.scale_y, scale.scale_z, z_floor
    )

    logger.info("Step 7: Engineering pylons and track tube...")
    all_pylons, path_tube = build_pylons_and_tube(path_points, ground_z, z_floor)

    logger.info("Step 8: Assembling 3MF file with baked colors...")
    terrain_mesh.metadata["name"] = "1_Terrain"
    terrain_mesh.visual.face_colors = TERRAIN_COLOR
    scene_parts = [terrain_mesh]

    if not city_mesh.is_empty:
        city_mesh.metadata["name"] = "2_Buildings"
        city_mesh.visual.face_colors = BUILDING_COLOR
        scene_parts.append(city_mesh)

    if not all_pylons.is_empty:
        all_pylons.metadata["name"] = "3_Pylons"
        all_pylons.visual.face_colors = PYLON_COLOR
        scene_parts.append(all_pylons)

    path_tube.metadata["name"] = "4_FlightPath"
    path_tube.visual.face_colors = FLIGHT_PATH_COLOR
    scene_parts.append(path_tube)

    height_z_mm = float(terrain_mesh.vertices[:, 2].max())

    if config.add_base:
        logger.info("Step 9: Adding print bed base plate...")
        base_plate = build_base_plate(
            scale.width_x_mm, scale.width_y_mm, config.base_thickness_mm, config.base_margin_mm
        )
        base_plate.metadata["name"] = "0_BasePlate"
        base_plate.visual.face_colors = BASE_PLATE_COLOR
        scene_parts.insert(0, base_plate)

    check_bambu_bed_fit(
        scale.width_x_mm + 2 * config.base_margin_mm,
        scale.width_y_mm + 2 * config.base_margin_mm,
        height_z_mm,
        config.bed_size_mm,
    )

    master_scene = trimesh.Scene(scene_parts)
    base_name = os.path.splitext(os.path.basename(config.kml_path))[0]
    output_path = f"{base_name}_Assembly.3mf"
    master_scene.export(output_path)
    logger.info("[SUCCESS] Saved to %s", output_path)
    return output_path
