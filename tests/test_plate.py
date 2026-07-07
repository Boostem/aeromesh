from __future__ import annotations

import logging

import pytest

from aeromesh.plate import build_base_plate, check_bambu_bed_fit


def test_base_plate_dimensions_include_margin():
    plate = build_base_plate(width_x_mm=100.0, width_y_mm=50.0, base_thickness_mm=4.0, base_margin_mm=6.0)

    bounds = plate.bounds  # (min, max) per axis
    extents = bounds[1] - bounds[0]

    assert extents[0] == pytest.approx(100.0 + 2 * 6.0)
    assert extents[1] == pytest.approx(50.0 + 2 * 6.0)
    assert extents[2] == pytest.approx(4.0)


def test_base_plate_sits_on_the_bed():
    plate = build_base_plate(width_x_mm=100.0, width_y_mm=50.0, base_thickness_mm=4.0, base_margin_mm=6.0)

    assert plate.bounds[0][2] == pytest.approx(0.0)
    assert plate.bounds[1][2] == pytest.approx(4.0)


def test_base_plate_spans_terrain_footprint_with_margin():
    plate = build_base_plate(width_x_mm=100.0, width_y_mm=50.0, base_thickness_mm=4.0, base_margin_mm=6.0)

    assert plate.bounds[0][0] == pytest.approx(-6.0)
    assert plate.bounds[1][0] == pytest.approx(106.0)


def test_check_bambu_bed_fit_returns_true_when_within_volume(caplog):
    with caplog.at_level(logging.INFO, logger="aeromesh.plate"):
        fits = check_bambu_bed_fit(width_x_mm=100, width_y_mm=100, height_z_mm=50, bed_size_mm=256)

    assert fits is True
    assert "fits within" in caplog.text


def test_check_bambu_bed_fit_returns_false_when_exceeding_volume(caplog):
    with caplog.at_level(logging.WARNING, logger="aeromesh.plate"):
        fits = check_bambu_bed_fit(width_x_mm=300, width_y_mm=100, height_z_mm=50, bed_size_mm=256)

    assert fits is False
    assert "exceeds" in caplog.text


@pytest.mark.parametrize("width_x,width_y,height_z", [(256, 256, 256), (256, 100, 50), (100, 100, 256)])
def test_check_bambu_bed_fit_boundary_is_inclusive(width_x, width_y, height_z):
    assert check_bambu_bed_fit(width_x, width_y, height_z, bed_size_mm=256) is True
