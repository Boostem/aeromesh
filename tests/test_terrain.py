from __future__ import annotations

import numpy as np
import pytest

from aeromesh.dem import DemGrid
from aeromesh.terrain import build_solid_terrain_mesh


def make_dem(nrows=4, ncols=4, elevation=100.0):
    return DemGrid(
        ncols=ncols,
        nrows=nrows,
        elevation_matrix=np.full((nrows, ncols), elevation, dtype=float),
        grid_lats=37.5 + 0.01 * np.arange(nrows),
        grid_lons=-122.5 + 0.01 * np.arange(ncols),
    )


def build_mesh(dem, scale_z=1, z_floor=4.0):
    return build_solid_terrain_mesh(
        dem, lon_min=-122.5, lat_min=37.5, scale_x=1000, scale_y=1000, scale_z=scale_z, z_floor=z_floor
    )


def test_terrain_mesh_is_watertight():
    mesh = build_mesh(make_dem())

    assert mesh.is_watertight


def test_terrain_mesh_vertex_count_is_top_plus_bottom():
    mesh = build_mesh(make_dem(nrows=5, ncols=6))

    assert len(mesh.vertices) == 2 * 5 * 6


def test_terrain_mesh_bottom_sits_at_z_floor():
    mesh = build_mesh(make_dem(elevation=200.0), z_floor=4.0)

    assert mesh.vertices[:, 2].min() == pytest.approx(4.0)


def test_terrain_mesh_top_reflects_elevation_and_scale():
    mesh = build_mesh(make_dem(elevation=200.0), scale_z=0.5, z_floor=4.0)

    assert mesh.vertices[:, 2].max() == pytest.approx(200.0 * 0.5 + 4.0)


def test_negative_elevation_is_clipped_to_zero_before_scaling():
    mesh = build_mesh(make_dem(elevation=-50.0), z_floor=4.0)

    # np.clip(elevation, 0, None) means below-sea-level DEM cells produce a
    # flat top at z_floor rather than dipping the terrain block below its own base.
    assert mesh.vertices[:, 2].max() == pytest.approx(4.0)
