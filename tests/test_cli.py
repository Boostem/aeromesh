from __future__ import annotations

import logging

from aeromesh.cli import build_arg_parser, main
from aeromesh.config import PipelineConfig


def test_arg_parser_defaults():
    args = build_arg_parser().parse_args(["flight.kml"])

    assert args.kml_file == "flight.kml"
    assert args.api_key is None
    assert args.target_width == 150.0
    assert args.base_thickness == 4.0
    assert args.base_margin == 6.0
    assert args.bed_size == 256.0
    assert args.no_base is False
    assert args.verbose is False


def test_arg_parser_no_base_flag():
    args = build_arg_parser().parse_args(["flight.kml", "--no-base"])
    assert args.no_base is True


def test_main_fails_without_api_key(monkeypatch, capsys):
    monkeypatch.delenv("OPENTOPO_API_KEY", raising=False)

    exit_code = main(["flight.kml"])

    assert exit_code == 1
    assert "OpenTopography API key" in capsys.readouterr().err


def test_main_reads_api_key_from_env(monkeypatch):
    monkeypatch.setenv("OPENTOPO_API_KEY", "env-key")
    captured = {}

    def fake_pipeline(config):
        captured["config"] = config
        return "out.3mf"

    monkeypatch.setattr("aeromesh.cli.automate_flight_to_3d", fake_pipeline)

    exit_code = main(["flight.kml"])

    assert exit_code == 0
    assert captured["config"].api_key == "env-key"


def test_main_cli_flag_overrides_env_var(monkeypatch):
    monkeypatch.setenv("OPENTOPO_API_KEY", "env-key")
    captured = {}
    monkeypatch.setattr(
        "aeromesh.cli.automate_flight_to_3d",
        lambda config: captured.setdefault("config", config) and "out.3mf",
    )

    main(["flight.kml", "--api-key", "cli-key"])

    assert captured["config"].api_key == "cli-key"


def test_main_passes_through_all_options(monkeypatch):
    monkeypatch.setenv("OPENTOPO_API_KEY", "env-key")
    captured = {}
    monkeypatch.setattr(
        "aeromesh.cli.automate_flight_to_3d",
        lambda config: captured.setdefault("config", config) and "out.3mf",
    )

    main([
        "flight.kml",
        "--target-width", "200",
        "--base-thickness", "5",
        "--base-margin", "10",
        "--bed-size", "180",
        "--no-base",
    ])

    config: PipelineConfig = captured["config"]
    assert config.target_width_mm == 200.0
    assert config.base_thickness_mm == 5.0
    assert config.base_margin_mm == 10.0
    assert config.bed_size_mm == 180.0
    assert config.add_base is False


def test_main_returns_1_on_missing_kml_file(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("OPENTOPO_API_KEY", "env-key")

    exit_code = main([str(tmp_path / "missing.kml")])

    assert exit_code == 1
    assert "KML file not found" in capsys.readouterr().err


def test_verbose_flag_enables_debug_logging(monkeypatch):
    monkeypatch.setenv("OPENTOPO_API_KEY", "env-key")
    monkeypatch.setattr("aeromesh.cli.automate_flight_to_3d", lambda config: "out.3mf")
    root_logger = logging.getLogger()
    original_handlers = root_logger.handlers[:]
    original_level = root_logger.level
    try:
        main(["flight.kml", "-v"])
        assert root_logger.level == logging.DEBUG
    finally:
        root_logger.handlers[:] = original_handlers
        root_logger.setLevel(original_level)
