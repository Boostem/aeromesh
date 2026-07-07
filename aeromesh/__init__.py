"""AeroMesh: Flight Telemetry to 3D Assembly.

Converts a ForeFlight KML track log into a multi-color, Bambu-Lab-ready
.3mf assembly: real terrain (DEM), OSM building extrusions, engineered
support pylons, the flight path itself, and a printable base plate.
"""

from .config import PipelineConfig
from .pipeline import automate_flight_to_3d

__version__ = "1.0.0"

__all__ = ["automate_flight_to_3d", "PipelineConfig", "__version__"]
