
"""Test command-line translation and error reporting."""

import json
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SUCCESS = 0
FAILURE = 1


def run_cli(input_path, output_path):
    """Execute the translator in a separate process."""
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "src.main",
            "--input",
            str(input_path),
            "--output",
            str(output_path),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_file_conversion(tmp_path):
    """Check conversion from a source file to JSON."""
    source = tmp_path / "input.conf"
    target = tmp_path / "output.json"
    source.write_text("@{ A = 0b101; }", encoding="utf-8")

    result = run_cli(source, target)

    assert result.returncode == SUCCESS
    assert json.loads(target.read_text()) == {"A": 5}


@pytest.mark.parametrize(
    "content, message",
    [
        ("@{ A = 0b1 }", "Syntax error"),
        ("#[UNKNOWN]", "Unknown constant"),
        ("#[mod(1, 0)]", "modulo by zero"),
    ],
)
def test_cli_errors(tmp_path, content, message):
    """Check error messages and unsuccessful exit codes."""
    source = tmp_path / "invalid.conf"
    target = tmp_path / "output.json"
    source.write_text(content, encoding="utf-8")

    result = run_cli(source, target)

    assert result.returncode == FAILURE
    assert message in result.stderr
    assert not target.exists()


def test_missing_input(tmp_path):
    """Check handling of a missing input file."""
    result = run_cli(
        tmp_path / "missing.conf",
        tmp_path / "output.json",
    )

    assert result.returncode == FAILURE
    assert "Error:" in result.stderr


@pytest.mark.parametrize(
    "filename, key, expected",
    [
        ("server.conf", "LIMIT", 16),
        ("game.conf", "BONUS", 8),
        ("warehouse.conf", "REMAINDER", 1),
    ],
)
def test_examples(tmp_path, filename, key, expected):
    """Check translation of all three example configurations."""
    source = ROOT / "examples" / filename
    target = tmp_path / "output.json"

    result = run_cli(source, target)

    assert result.returncode == SUCCESS
    assert json.loads(target.read_text())[key] == expected
