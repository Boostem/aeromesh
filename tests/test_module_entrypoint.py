"""End-to-end check that `python -m aeromesh` actually works as a CLI,
exercising aeromesh/__main__.py in a real subprocess."""

from __future__ import annotations

import subprocess
import sys


def test_python_dash_m_aeromesh_shows_help():
    result = subprocess.run(
        [sys.executable, "-m", "aeromesh", "--help"],
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert result.returncode == 0
    assert "usage: aeromesh" in result.stdout


def test_python_dash_m_aeromesh_fails_without_api_key(tmp_path):
    missing_kml = tmp_path / "missing.kml"
    result = subprocess.run(
        [sys.executable, "-m", "aeromesh", str(missing_kml)],
        capture_output=True,
        text=True,
        timeout=30,
        env={"PATH": "/usr/bin:/bin"},
    )

    assert result.returncode == 1
    assert "OpenTopography API key" in result.stderr
