"""Constants and the pipeline configuration object."""

from __future__ import annotations

from dataclasses import dataclass

# Bambu Lab printable volumes (mm), for the build-plate fit check.
BAMBU_BED_SIZES: dict[str, tuple[int, int, int]] = {
    "a1_mini": (180, 180, 180),
    "a1": (256, 256, 256),
    "p1p": (256, 256, 256),
    "p1s": (256, 256, 256),
    "x1c": (256, 256, 256),
}

# SRTM NODATA sentinel is typically -9999; anything below this threshold
# is treated as missing data rather than a legitimate low elevation.
NODATA_THRESHOLD = -1000.0


@dataclass(frozen=True)
class PipelineConfig:
    """Tunable parameters for a single flight-log-to-3MF run."""

    kml_path: str
    api_key: str
    target_width_mm: float = 150.0
    padding_deg: float = 0.02
    z_scale_exaggeration: float = 2.5
    max_points: int = 800
    base_thickness_mm: float = 4.0
    base_margin_mm: float = 6.0
    bed_size_mm: float = 256.0
    add_base: bool = True

    def __post_init__(self) -> None:
        if not self.api_key:
            raise ValueError("An OpenTopography API key is required.")
        if self.target_width_mm <= 0:
            raise ValueError("target_width_mm must be positive.")
        if self.max_points < 2:
            raise ValueError("max_points must be at least 2.")
        if self.base_thickness_mm < 0:
            raise ValueError("base_thickness_mm cannot be negative.")
        if self.base_margin_mm < 0:
            raise ValueError("base_margin_mm cannot be negative.")
        if self.bed_size_mm <= 0:
            raise ValueError("bed_size_mm must be positive.")
