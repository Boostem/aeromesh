from __future__ import annotations

import numpy as np
import pytest
import trimesh

from aeromesh.pylons import build_pylons_and_tube


def test_raises_when_fewer_than_two_points():
    path_points = np.array([[0.0, 0.0, 10.0]])
    ground_z = np.array([0.0])

    with pytest.raises(ValueError, match="at least 2 flight-path points"):
        build_pylons_and_tube(path_points, ground_z, z_floor=4.0)


def test_builds_pylons_when_path_is_above_ground():
    path_points = np.array([[i * 10.0, 0.0, 50.0] for i in range(5)])
    ground_z = np.zeros(5)

    pylons, tube = build_pylons_and_tube(path_points, ground_z, z_floor=4.0, max_pylons=40)

    assert not pylons.is_empty
    assert not tube.is_empty


def test_no_pylons_when_path_touches_ground():
    path_points = np.array([[i * 10.0, 0.0, 0.0] for i in range(5)])
    ground_z = np.zeros(5)

    pylons, tube = build_pylons_and_tube(path_points, ground_z, z_floor=4.0)

    assert pylons.is_empty
    assert not tube.is_empty


def test_respects_max_pylons_sampling_step():
    n_points = 400
    path_points = np.array([[i * 1.0, 0.0, 50.0] for i in range(n_points)])
    ground_z = np.zeros(n_points)
    max_pylons = 10

    pylons, _ = build_pylons_and_tube(path_points, ground_z, z_floor=4.0, max_pylons=max_pylons)

    step = max(1, n_points // max_pylons)
    expected_samples = len(range(0, n_points, step))
    # Each sample with positive height becomes one cylinder; a cylinder has
    # a fixed section count, so pylon face count scales with sample count.
    single_pylon = trimesh.creation.cylinder(radius=0.8, height=46.0)
    assert len(pylons.faces) == expected_samples * len(single_pylon.faces)


def test_sweep_polygon_failure_falls_back_to_cylinders(monkeypatch):
    path_points = np.array([[i * 10.0, 0.0, 0.0] for i in range(5)])
    ground_z = np.zeros(5)

    def boom(**kwargs):
        raise RuntimeError("degenerate path")

    monkeypatch.setattr("aeromesh.pylons.trimesh.creation.sweep_polygon", boom)

    _, tube = build_pylons_and_tube(path_points, ground_z, z_floor=4.0)

    assert not tube.is_empty


def test_z_floor_shifts_tube_but_not_ground_reference():
    path_points = np.array([[0.0, 0.0, 10.0], [10.0, 0.0, 10.0]])
    ground_z = np.zeros(2)
    z_floor = 4.0

    _, tube = build_pylons_and_tube(path_points, ground_z, z_floor=z_floor)

    assert tube.vertices[:, 2].min() >= z_floor - 1e-6
