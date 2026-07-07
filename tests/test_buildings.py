from __future__ import annotations

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
import trimesh
from shapely.geometry import LineString, Polygon

from aeromesh.buildings import (
    DEFAULT_BUILDING_HEIGHT_M,
    LEVEL_HEIGHT_M,
    _parse_building_height_m,
    build_city_mesh,
)


def flat_interp(points):
    return np.zeros(len(points))


# --------------------------------------------------------------------------
# _parse_building_height_m
# --------------------------------------------------------------------------
@pytest.mark.parametrize(
    "row, expected",
    [
        (pd.Series({"height": "12.5"}), 12.5),
        (pd.Series({"height": "12.5 m"}), 12.5),
        (pd.Series({"height": "12"}), 12.0),
        (pd.Series({"building:levels": "4"}), 4 * LEVEL_HEIGHT_M),
        (pd.Series({}), DEFAULT_BUILDING_HEIGHT_M),
        (pd.Series({"height": None}), DEFAULT_BUILDING_HEIGHT_M),
        (pd.Series({"height": "not-a-number"}), DEFAULT_BUILDING_HEIGHT_M),
        (pd.Series({"height": "1.2.3"}), DEFAULT_BUILDING_HEIGHT_M),
        (pd.Series({"height": "..."}), DEFAULT_BUILDING_HEIGHT_M),
    ],
)
def test_parse_building_height(row, expected):
    assert _parse_building_height_m(row) == pytest.approx(expected)


def test_height_tag_takes_priority_over_levels():
    row = pd.Series({"height": "30", "building:levels": "2"})
    assert _parse_building_height_m(row) == pytest.approx(30.0)


# --------------------------------------------------------------------------
# build_city_mesh
# --------------------------------------------------------------------------
def test_returns_empty_mesh_when_osm_fetch_fails(monkeypatch):
    def boom(**kwargs):
        raise RuntimeError("overpass timeout")

    monkeypatch.setattr("aeromesh.buildings.ox.features_from_bbox", boom)

    mesh = build_city_mesh(-122.5, 37.5, -122.4, 37.6, flat_interp, 1000, 1000, 1, 4.0)

    assert isinstance(mesh, trimesh.Trimesh)
    assert mesh.is_empty


def test_returns_empty_mesh_when_no_buildings_found(monkeypatch):
    empty_gdf = gpd.GeoDataFrame({"geometry": []})
    monkeypatch.setattr("aeromesh.buildings.ox.features_from_bbox", lambda **kwargs: empty_gdf)

    mesh = build_city_mesh(-122.5, 37.5, -122.4, 37.6, flat_interp, 1000, 1000, 1, 4.0)

    assert mesh.is_empty


def test_extrudes_valid_building_footprint(monkeypatch):
    square = Polygon([(-122.50, 37.50), (-122.499, 37.50), (-122.499, 37.501), (-122.50, 37.501)])
    gdf = gpd.GeoDataFrame({"geometry": [square], "height": ["10"]})
    monkeypatch.setattr("aeromesh.buildings.ox.features_from_bbox", lambda **kwargs: gdf)

    mesh = build_city_mesh(
        -122.5, 37.5, -122.4, 37.6, flat_interp, scale_x=100000, scale_y=100000, scale_z=1, z_floor=4.0
    )

    assert not mesh.is_empty
    assert mesh.vertices[:, 2].max() > 4.0


def test_skips_invalid_geometry_without_crashing(monkeypatch):
    not_a_polygon = LineString([(0, 0), (1, 1)])
    gdf = gpd.GeoDataFrame({"geometry": [not_a_polygon]})
    monkeypatch.setattr("aeromesh.buildings.ox.features_from_bbox", lambda **kwargs: gdf)

    mesh = build_city_mesh(-122.5, 37.5, -122.4, 37.6, flat_interp, 1000, 1000, 1, 4.0)

    assert mesh.is_empty


def test_skips_self_intersecting_polygon(monkeypatch, caplog):
    import logging

    # A bowtie/hourglass shape: is_valid is False for a self-intersecting ring.
    bowtie = Polygon([(0, 0), (1, 1), (1, 0), (0, 1)])
    assert not bowtie.is_valid
    gdf = gpd.GeoDataFrame({"geometry": [bowtie]})
    monkeypatch.setattr("aeromesh.buildings.ox.features_from_bbox", lambda **kwargs: gdf)

    with caplog.at_level(logging.INFO, logger="aeromesh.buildings"):
        mesh = build_city_mesh(-122.5, 37.5, -122.4, 37.6, flat_interp, 1000, 1000, 1, 4.0)

    assert mesh.is_empty
    assert "Skipped 1" in caplog.text


def test_skips_building_that_fails_to_extrude(monkeypatch, caplog):
    import logging

    square = Polygon([(-122.50, 37.50), (-122.499, 37.50), (-122.499, 37.501), (-122.50, 37.501)])
    gdf = gpd.GeoDataFrame({"geometry": [square]})
    monkeypatch.setattr("aeromesh.buildings.ox.features_from_bbox", lambda **kwargs: gdf)

    def boom(*args, **kwargs):
        raise RuntimeError("triangulation failed")

    monkeypatch.setattr("aeromesh.buildings.trimesh.creation.extrude_polygon", boom)

    with caplog.at_level(logging.INFO, logger="aeromesh.buildings"):
        mesh = build_city_mesh(-122.5, 37.5, -122.4, 37.6, flat_interp, 1000, 1000, 1, 4.0)

    assert mesh.is_empty
    assert "Skipped 1" in caplog.text


def test_handles_multipolygon_geometry(monkeypatch):
    from shapely.geometry import MultiPolygon

    square_a = Polygon([(-122.50, 37.50), (-122.499, 37.50), (-122.499, 37.501), (-122.50, 37.501)])
    square_b = Polygon([(-122.48, 37.52), (-122.479, 37.52), (-122.479, 37.521), (-122.48, 37.521)])
    multi = MultiPolygon([square_a, square_b])
    gdf = gpd.GeoDataFrame({"geometry": [multi]})
    monkeypatch.setattr("aeromesh.buildings.ox.features_from_bbox", lambda **kwargs: gdf)

    mesh = build_city_mesh(
        -122.5, 37.5, -122.4, 37.6, flat_interp, scale_x=100000, scale_y=100000, scale_z=1, z_floor=4.0
    )

    assert not mesh.is_empty


def test_chunked_concatenation_across_many_buildings(monkeypatch):
    # Exceed CHUNK_SIZE (250) so the >1 chunk concatenation path executes.
    squares = []
    for i in range(300):
        offset = i * 0.0005
        squares.append(
            Polygon(
                [
                    (-122.50 + offset, 37.50),
                    (-122.499 + offset, 37.50),
                    (-122.499 + offset, 37.501),
                    (-122.50 + offset, 37.501),
                ]
            )
        )
    gdf = gpd.GeoDataFrame({"geometry": squares})
    monkeypatch.setattr("aeromesh.buildings.ox.features_from_bbox", lambda **kwargs: gdf)

    mesh = build_city_mesh(
        -122.5, 37.5, -122.4, 37.6, flat_interp, scale_x=100000, scale_y=100000, scale_z=1, z_floor=4.0
    )

    assert not mesh.is_empty
