"""KML parsing: extract a flight path as an array of [lon, lat, alt_m]."""

from __future__ import annotations

import logging

import numpy as np

logger = logging.getLogger(__name__)

try:
    import defusedxml.ElementTree as ET

    _XML_HARDENED = True
except ImportError:  # pragma: no cover - exercised only without defusedxml installed
    import xml.etree.ElementTree as ET  # type: ignore[no-redef]

    _XML_HARDENED = False

if not _XML_HARDENED:
    logger.warning(
        "'defusedxml' is not installed - parsing KML with the standard "
        "library's XML parser, which is not hardened against malicious "
        "XML. Run 'pip install defusedxml' to fix this."
    )


def parse_kml_coordinates(kml_path: str, max_points: int) -> np.ndarray:
    """Extract [lon, lat, alt_m] points from a ForeFlight KML.

    The result is downsampled to at most ``max_points`` rows while always
    keeping the first and last point (departure/arrival).
    """
    tree = ET.parse(kml_path)
    root = tree.getroot()
    raw_coords: list[list[float]] = []

    for elem in root.iter():
        if "coord" in elem.tag.lower() and elem.text:
            parts = elem.text.strip().replace(",", " ").split()
            for i in range(0, len(parts) - 2, 3):
                try:
                    lon, lat, alt_m = float(parts[i]), float(parts[i + 1]), float(parts[i + 2])
                    raw_coords.append([lon, lat, alt_m])
                except ValueError:
                    continue

    if not raw_coords:
        raise ValueError("No valid coordinates found in KML.")

    if len(raw_coords) > max_points:
        # np.linspace guarantees the cap is respected exactly and keeps
        # the departure/arrival points, unlike a fixed stride slice.
        idx = np.linspace(0, len(raw_coords) - 1, max_points, dtype=int)
        raw_coords = [raw_coords[i] for i in idx]
        logger.info("Downsampled to %d points for optimization.", len(raw_coords))

    return np.array(raw_coords)
