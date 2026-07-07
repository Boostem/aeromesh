from __future__ import annotations

import os

import numpy as np
import pytest
import trimesh

from aeromesh.config import PipelineConfig
from aeromesh.dem import DemGrid
from aeromesh.pipeline import automate_flight_to_3d


def fake_dem():
    nrows, ncols = 6, 6
    return DemGrid(
        ncols=ncols,
        nrows=nrows,
        elevation_matrix=np.full((nrows, ncols), 300.0),
        grid_lats=37.48 + 0.02 * np.arange(nrows),
        grid_lons=-122.52 + 0.02 * np.arange(ncols),
    )


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Every pipeline test runs fully offline: DEM and OSM calls are stubbed."""
    monkeypatch.setattr("aeromesh.pipeline.fetch_dem", lambda *a, **k: fake_dem())
    monkeypatch.setattr("aeromesh.pipeline.build_city_mesh", lambda *a, **k: trimesh.Trimesh())


def test_raises_when_kml_file_missing(tmp_path):
    config = PipelineConfig(kml_path=str(tmp_path / "missing.kml"), api_key="key")

    with pytest.raises(ValueError, match="KML file not found"):
        automate_flight_to_3d(config)


def test_full_pipeline_exports_3mf(sample_kml_path, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = PipelineConfig(kml_path=sample_kml_path, api_key="key", max_points=50)

    output_path = automate_flight_to_3d(config)

    assert output_path.endswith("_Assembly.3mf")
    assert os.path.isfile(output_path)
    assert os.path.getsize(output_path) > 0


def test_pipeline_without_base_plate(sample_kml_path, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = PipelineConfig(kml_path=sample_kml_path, api_key="key", add_base=False)

    output_path = automate_flight_to_3d(config)

    scene = trimesh.load(output_path)
    assert "0_BasePlate" not in scene.geometry


def test_pipeline_with_base_plate_includes_it(sample_kml_path, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = PipelineConfig(kml_path=sample_kml_path, api_key="key", add_base=True)

    output_path = automate_flight_to_3d(config)

    scene = trimesh.load(output_path)
    assert "0_BasePlate" in scene.geometry
    assert "1_Terrain" in scene.geometry
    assert "4_FlightPath" in scene.geometry


def test_pipeline_includes_pylons_when_path_clears_terrain(tmp_path, monkeypatch):
    from conftest import make_gx_track_kml

    flat_dem = DemGrid(
        ncols=4, nrows=4,
        elevation_matrix=np.zeros((4, 4)),
        grid_lats=37.48 + 0.02 * np.arange(4),
        grid_lons=-122.52 + 0.02 * np.arange(4),
    )
    monkeypatch.setattr("aeromesh.pipeline.fetch_dem", lambda *a, **k: flat_dem)

    points = [(-122.50, 37.50, 500.0), (-122.49, 37.51, 500.0), (-122.48, 37.52, 500.0)]
    kml_path = tmp_path / "high_flight.kml"
    kml_path.write_text(make_gx_track_kml(points))
    monkeypatch.chdir(tmp_path)
    config = PipelineConfig(kml_path=str(kml_path), api_key="key")

    output_path = automate_flight_to_3d(config)

    scene = trimesh.load(output_path)
    assert "3_Pylons" in scene.geometry


def test_pipeline_includes_buildings_when_present(sample_kml_path, tmp_path, monkeypatch):
    building = trimesh.creation.box([1, 1, 1])
    monkeypatch.setattr("aeromesh.pipeline.build_city_mesh", lambda *a, **k: building)
    monkeypatch.chdir(tmp_path)
    config = PipelineConfig(kml_path=sample_kml_path, api_key="key")

    output_path = automate_flight_to_3d(config)

    scene = trimesh.load(output_path)
    assert "2_Buildings" in scene.geometry


def test_output_filename_derived_from_kml_basename(tmp_path, sample_points, monkeypatch):
    from conftest import make_gx_track_kml

    kml_path = tmp_path / "my_awesome_flight.kml"
    kml_path.write_text(make_gx_track_kml(sample_points))
    monkeypatch.chdir(tmp_path)
    config = PipelineConfig(kml_path=str(kml_path), api_key="key")

    output_path = automate_flight_to_3d(config)

    assert output_path == "my_awesome_flight_Assembly.3mf"
