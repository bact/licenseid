# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The CLI gives the detector a file's name with its text, as
``detect(file_path=...)`` reads it: a ``LICENSE`` file is a licence text
(``classify.is_pure_license_text``). Roadmap item 78: python-dateutil 3.0.0's
``LICENSE``, an Apache-2.0 notice above the BSD-3-Clause text, answered
``Apache-2.0`` through the CLI and nothing through the API."""

from pathlib import Path

import pytest
from click.testing import CliRunner
from long_text_db import DB_PATH, long_text_detector

from licenseid.cli import cli

REAL = (
    Path(__file__).parent / "fixtures" / "real-files" / "python-dateutil-3.0.0-LICENSE"
)


def _file(tmp_path: Path, name: str) -> Path:
    path = tmp_path / name
    path.write_bytes(REAL.read_bytes())
    return path


@pytest.mark.parametrize(
    ("name", "answer"),
    [("LICENSE", ""), ("NOTES.txt", "Apache-2.0")],
)
@pytest.mark.parametrize("command", ["detect", "is-osi"])
def test_the_cli_reads_a_file_as_the_api_does(
    tmp_path: Path, name: str, answer: str, command: str
) -> None:
    """``detect`` and ``is-*`` answer as ``detect(file_path=...)``: the same
    text named ``LICENSE`` is a licence text, and gives no answer."""
    path = _file(tmp_path, name)
    api = long_text_detector().detect(file_path=path)
    expected = api[0]["expression"] if api and api[0]["score"] >= 0.85 else ""
    assert expected == answer, "the name decides, in the API"
    result = CliRunner().invoke(cli, ["--db", DB_PATH, command, str(path)])
    assert result.exit_code == (0 if answer else 1)
    assert result.stdout.startswith(f"EXPRESSION={answer}\t")


def test_standard_input_has_no_name(tmp_path: Path) -> None:
    """Piped, the text has no name: it is read as ``detect(text=...)``."""
    text = _file(tmp_path, "LICENSE").read_text("utf-8")
    long_text_detector()  # builds the shared database
    result = CliRunner().invoke(cli, ["--db", DB_PATH, "detect"], input=text)
    assert result.stdout.startswith("EXPRESSION=Apache-2.0\t")
