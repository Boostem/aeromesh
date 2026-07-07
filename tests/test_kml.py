from __future__ import annotations

import numpy as np
import pytest
from conftest import make_coordinates_kml, make_gx_track_kml

from aeromesh.kml import parse_kml_coordinates


def test_parses_gx_coord_elements(tmp_path, sample_points):
    path = tmp_path / "flight.kml"
    path.write_text(make_gx_track_kml(sample_points))

    result = parse_kml_coordinates(str(path), max_points=800)

    assert result.shape == (len(sample_points), 3)
    np.testing.assert_allclose(result, np.array(sample_points))


def test_parses_coordinates_element(tmp_path, sample_points):
    path = tmp_path / "flight.kml"
    path.write_text(make_coordinates_kml(sample_points))

    result = parse_kml_coordinates(str(path), max_points=800)

    assert result.shape == (len(sample_points), 3)
    np.testing.assert_allclose(result, np.array(sample_points))


def test_raises_on_no_valid_coordinates(tmp_path):
    path = tmp_path / "empty.kml"
    path.write_text("<kml><Document></Document></kml>")

    with pytest.raises(ValueError, match="No valid coordinates"):
        parse_kml_coordinates(str(path), max_points=800)


def test_skips_malformed_numeric_tuples(tmp_path):
    path = tmp_path / "flight.kml"
    path.write_text(
        '<kml xmlns:gx="http://www.google.com/kml/ext/2.2">'
        "<Document><Placemark><gx:Track>"
        "<gx:coord>-122.5 37.5 100</gx:coord>"
        "<gx:coord>not a number here</gx:coord>"
        "<gx:coord>-122.4 37.6 150</gx:coord>"
        "</gx:Track></Placemark></Document></kml>"
    )

    result = parse_kml_coordinates(str(path), max_points=800)

    assert result.shape == (2, 3)
    np.testing.assert_allclose(result[0], [-122.5, 37.5, 100])
    np.testing.assert_allclose(result[1], [-122.4, 37.6, 150])


def test_downsamples_and_keeps_endpoints(tmp_path):
    points = [(-122.5 + i * 0.001, 37.5 + i * 0.001, float(i)) for i in range(1000)]
    path = tmp_path / "flight.kml"
    path.write_text(make_gx_track_kml(points))

    result = parse_kml_coordinates(str(path), max_points=100)

    assert result.shape == (100, 3)
    np.testing.assert_allclose(result[0], points[0])
    np.testing.assert_allclose(result[-1], points[-1])


def test_does_not_downsample_when_under_cap(tmp_path, sample_points):
    path = tmp_path / "flight.kml"
    path.write_text(make_gx_track_kml(sample_points))

    result = parse_kml_coordinates(str(path), max_points=800)

    assert result.shape == (len(sample_points), 3)
