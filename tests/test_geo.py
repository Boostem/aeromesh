from __future__ import annotations

import numpy as np
import pytest

from aeromesh.geo import ScaleFactors, compute_scale_factors


def test_width_x_matches_target_width():
    scale = compute_scale_factors(
        lon_min=-122.50, lon_max=-122.40, lat_min=37.50, lat_max=37.60,
        target_width_mm=150.0, z_scale_exaggeration=2.5,
    )

    assert isinstance(scale, ScaleFactors)
    assert scale.width_x_mm == pytest.approx(150.0)


def test_width_y_preserves_real_world_aspect_ratio():
    lon_min, lon_max, lat_min, lat_max = -122.50, -122.40, 37.50, 37.60
    scale = compute_scale_factors(lon_min, lon_max, lat_min, lat_max, target_width_mm=150.0, z_scale_exaggeration=2.5)

    lat_dist_m = (lat_max - lat_min) * 111_000
    lon_dist_m = (lon_max - lon_min) * 111_000 * np.cos(np.radians((lat_min + lat_max) / 2))
    expected_width_y = 150.0 * (lat_dist_m / lon_dist_m)

    assert scale.width_y_mm == pytest.approx(expected_width_y)


def test_scale_z_scales_linearly_with_exaggeration():
    kwargs = dict(lon_min=-122.50, lon_max=-122.40, lat_min=37.50, lat_max=37.60, target_width_mm=150.0)

    scale_1x = compute_scale_factors(**kwargs, z_scale_exaggeration=1.0)
    scale_2x = compute_scale_factors(**kwargs, z_scale_exaggeration=2.0)

    assert scale_2x.scale_z == pytest.approx(scale_1x.scale_z * 2)


def test_square_degree_box_at_equator_has_equal_scales():
    # At the equator, cos(0) == 1, so a square lon/lat box maps to a
    # square model with scale_x == scale_y.
    scale = compute_scale_factors(
        lon_min=0.0, lon_max=1.0, lat_min=0.0, lat_max=1.0,
        target_width_mm=100.0, z_scale_exaggeration=1.0,
    )

    assert scale.scale_x == pytest.approx(scale.scale_y, rel=1e-3)
    assert scale.width_x_mm == pytest.approx(scale.width_y_mm, rel=1e-3)
