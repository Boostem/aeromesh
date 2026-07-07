"""Command-line entry point: ``python -m aeromesh`` / ``aeromesh``."""

from __future__ import annotations

import argparse
import logging
import os
import sys

from .config import PipelineConfig
from .pipeline import automate_flight_to_3d


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aeromesh",
        description="Convert a ForeFlight KML track log to a Bambu-Lab-ready 3D multi-color assembly.",
    )
    parser.add_argument("kml_file", help="Path to the .kml track log")
    parser.add_argument("--api-key", help="OpenTopography API key (or set OPENTOPO_API_KEY env var)")
    parser.add_argument("--target-width", type=float, default=150.0, help="Model width in mm (default: 150)")
    parser.add_argument("--base-thickness", type=float, default=4.0, help="Base plate thickness in mm (default: 4)")
    parser.add_argument(
        "--base-margin", type=float, default=6.0, help="Base plate margin around terrain in mm (default: 6)"
    )
    parser.add_argument(
        "--bed-size",
        type=float,
        default=256.0,
        help="Printer bed size in mm for the fit check, e.g. 180 for A1 mini, 256 for X1C/P1S/A1 (default: 256)",
    )
    parser.add_argument("--no-base", action="store_true", help="Skip adding the base plate")
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Enable debug-level logging"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(message)s",
        stream=sys.stdout,
        force=True,
    )

    api_key = args.api_key or os.getenv("OPENTOPO_API_KEY")

    try:
        config = PipelineConfig(
            kml_path=args.kml_file,
            api_key=api_key,
            target_width_mm=args.target_width,
            base_thickness_mm=args.base_thickness,
            base_margin_mm=args.base_margin,
            bed_size_mm=args.bed_size,
            add_base=not args.no_base,
        )
        automate_flight_to_3d(config)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
