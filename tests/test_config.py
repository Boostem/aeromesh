from __future__ import annotations

import pytest

from aeromesh.config import PipelineConfig


def make_config(**overrides):
    defaults = dict(kml_path="flight.kml", api_key="key")
    defaults.update(overrides)
    return PipelineConfig(**defaults)


def test_valid_config_constructs():
    config = make_config()
    assert config.kml_path == "flight.kml"


@pytest.mark.parametrize(
    "overrides, match",
    [
        ({"api_key": ""}, "API key is required"),
        ({"api_key": None}, "API key is required"),
        ({"target_width_mm": 0}, "target_width_mm must be positive"),
        ({"target_width_mm": -5}, "target_width_mm must be positive"),
        ({"max_points": 1}, "max_points must be at least 2"),
        ({"base_thickness_mm": -1}, "base_thickness_mm cannot be negative"),
        ({"base_margin_mm": -1}, "base_margin_mm cannot be negative"),
        ({"bed_size_mm": 0}, "bed_size_mm must be positive"),
    ],
)
def test_invalid_config_raises(overrides, match):
    with pytest.raises(ValueError, match=match):
        make_config(**overrides)
