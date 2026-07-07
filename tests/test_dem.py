from __future__ import annotations

from unittest.mock import Mock

import numpy as np
import pytest
import requests
from conftest import make_aaigrid_text

from aeromesh.dem import DemGrid, fetch_dem


def _fake_response(text: str, status_ok: bool = True) -> Mock:
    response = Mock()
    response.text = text
    if status_ok:
        response.raise_for_status = Mock(return_value=None)
    else:
        response.raise_for_status = Mock(side_effect=requests.HTTPError("boom"))
    return response


def test_fetch_dem_success_first_attempt(monkeypatch):
    body = make_aaigrid_text(ncols=3, nrows=3, fill_value=250.0)
    monkeypatch.setattr(requests, "get", Mock(return_value=_fake_response(body)))
    monkeypatch.setattr("aeromesh.dem.time.sleep", Mock())

    dem = fetch_dem(-122.5, 37.5, -122.4, 37.6, api_key="key")

    assert isinstance(dem, DemGrid)
    assert dem.ncols == 3
    assert dem.nrows == 3
    assert dem.elevation_matrix.shape == (3, 3)
    np.testing.assert_allclose(dem.elevation_matrix, 250.0)
    requests.get.assert_called_once()


def test_fetch_dem_masks_nodata(monkeypatch):
    body = make_aaigrid_text(ncols=2, nrows=2, fill_value=500.0, nodata_cells=[(0, 0)])
    monkeypatch.setattr(requests, "get", Mock(return_value=_fake_response(body)))
    monkeypatch.setattr("aeromesh.dem.time.sleep", Mock())

    dem = fetch_dem(-122.5, 37.5, -122.4, 37.6, api_key="key")

    # NODATA (-9999) cells become 0.0 rather than poisoning downstream data.
    assert 0.0 in dem.elevation_matrix
    assert -9999.0 not in dem.elevation_matrix


def test_fetch_dem_preserves_legit_negative_elevation(monkeypatch):
    body = make_aaigrid_text(ncols=2, nrows=2, fill_value=-50.0)
    monkeypatch.setattr(requests, "get", Mock(return_value=_fake_response(body)))
    monkeypatch.setattr("aeromesh.dem.time.sleep", Mock())

    dem = fetch_dem(-122.5, 37.5, -122.4, 37.6, api_key="key")

    # -50m (e.g. Death Valley) is a legitimate elevation, not NODATA, and
    # must survive the masking step untouched.
    np.testing.assert_allclose(dem.elevation_matrix, -50.0)


def test_fetch_dem_retries_then_succeeds(monkeypatch):
    good_body = make_aaigrid_text(ncols=2, nrows=2, fill_value=10.0)
    responses = [requests.RequestException("network blip"), _fake_response(good_body)]

    def fake_get(*args, **kwargs):
        result = responses.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(requests, "get", Mock(side_effect=fake_get))
    monkeypatch.setattr("aeromesh.dem.time.sleep", Mock())

    dem = fetch_dem(-122.5, 37.5, -122.4, 37.6, api_key="key", retries=2)

    assert dem.ncols == 2
    np.testing.assert_allclose(dem.elevation_matrix, 10.0)


def test_fetch_dem_raises_after_exhausting_retries(monkeypatch):
    monkeypatch.setattr(requests, "get", Mock(side_effect=requests.RequestException("down")))
    monkeypatch.setattr("aeromesh.dem.time.sleep", Mock())

    with pytest.raises(ValueError, match="DEM download failed after retries"):
        fetch_dem(-122.5, 37.5, -122.4, 37.6, api_key="key", retries=1)

    assert requests.get.call_count == 2  # initial attempt + 1 retry


def test_fetch_dem_rejects_unexpected_response_body(monkeypatch):
    monkeypatch.setattr(requests, "get", Mock(return_value=_fake_response("<html>rate limited</html>")))
    monkeypatch.setattr("aeromesh.dem.time.sleep", Mock())

    with pytest.raises(ValueError, match="DEM download failed after retries"):
        fetch_dem(-122.5, 37.5, -122.4, 37.6, api_key="key", retries=0)


def test_fetch_dem_grid_coordinates(monkeypatch):
    body = make_aaigrid_text(ncols=2, nrows=2, xllcorner=-100.0, yllcorner=30.0, cellsize=0.5, fill_value=1.0)
    monkeypatch.setattr(requests, "get", Mock(return_value=_fake_response(body)))
    monkeypatch.setattr("aeromesh.dem.time.sleep", Mock())

    dem = fetch_dem(-100.0, 30.0, -99.0, 31.0, api_key="key")

    np.testing.assert_allclose(dem.grid_lons, [-100.0, -99.5])
    np.testing.assert_allclose(dem.grid_lats, [30.0, 30.5])
