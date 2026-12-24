# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The CLI gives the detector a file's name with its text, as
``detect(file_path=...)`` reads it: a ``LICENSE`` file is a licence text
(``classify.is_pure_license_text``). Roadmap item 78: python-dateutil 3.0.0's
``LICENSE``, an Apache-2.0 notice above the BSD-3-Clause text, answered
``Apache-2.0`` through the CLI and nothing through the API."""

import json
from pathlib import Path

import pytest
from click.testing import CliRunner
from conftest import GivenWarnings
from long_text_db import DB_PATH, long_text_detector

from licenseid.classify import is_pure_license_text
from licenseid.cli import cli
from licenseid.grantsubject import grants

FIXTURES = Path(__file__).parent / "fixtures"
GPL3_ONLY = (
    "This program is free software: you can redistribute it and/or modify it"
    " under the terms of the GNU General Public License as published by the Free"
    " Software Foundation, version 3.\n\nThis program is distributed in the hope"
    " that it will be useful, but WITHOUT ANY WARRANTY; without even the implied"
    " warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU"
    " General Public License for more details.\n"
)
NOTICES = {
    "swig": (FIXTURES / "mixed-content-curated/GPL-3.0-or-later/swig.txt"),
    "tlwg": (
        FIXTURES / "mixed-content-curated/"
        "GPL-2.0-or-later_WITH_Font-exception-2.0/fonts-tlwg.txt"
    ),
    "agpl-only": FIXTURES / "mixed-content/AGPL-1.0-only/lib_mock_agpl-1.0-only_1.py",
    "gfdl": FIXTURES
    / "mixed-content/GFDL-1.2-or-later/lib_mock_gfdl-1.2-or-later_3.py",
}
REAL = (
    Path(__file__).parent / "fixtures" / "real-files" / "python-dateutil-3.0.0-LICENSE"
)


def _file(tmp_path: Path, name: str) -> Path:
    path = tmp_path / name
    path.write_bytes(REAL.read_bytes())
    return path


@pytest.mark.parametrize(
    ("name", "answer"),
    [("LICENSE", ""), ("NOTES.txt", "")],
)
@pytest.mark.parametrize("command", ["detect", "is-osi"])
def test_the_cli_reads_a_file_as_the_api_does(
    tmp_path: Path, name: str, answer: str, command: str
) -> None:
    """``detect`` and ``is-*`` answer as ``detect(file_path=...)``. Named
    ``LICENSE`` the text is a licence text; under any name its BSD-3-Clause
    text found whole refuses the Apache-2.0 notice's answer (half of it)."""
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
    assert result.stdout.startswith("EXPRESSION=\t")


def _read(text: str) -> list[tuple[str, float, bool | None]]:
    results = long_text_detector().detect(text=text)
    return [(r["expression"], r["score"], r["variant_stated"]) for r in results]


@pytest.mark.parametrize("name", ["LICENSE", "COPYING", "LICENSE.md"])
@pytest.mark.parametrize("notice", [*NOTICES, "gpl3-only"])
def test_a_licence_file_that_states_a_grant_is_a_notice(
    tmp_path: Path, name: str, notice: str, given: GivenWarnings
) -> None:
    """A ``LICENSE`` or ``COPYING`` file that holds a GNU notice is read as the
    notice it is, not as a licence text: its answer, score and
    ``VARIANT_STATED`` are those of its text alone (on 0.10.2's name rule a
    GPL-3.0 notice answered ``AGPL-3.0-only``)."""
    text = GPL3_ONLY if notice == "gpl3-only" else NOTICES[notice].read_text("utf-8")
    path = tmp_path / name
    path.write_text(text, "utf-8")
    alone = _read(text)
    said = given.lines()
    assert alone and alone[0][1] >= 0.85, "the text alone answers"
    named = long_text_detector().detect(file_path=path)
    assert [(r["expression"], r["score"], r["variant_stated"]) for r in named] == alone
    assert given.lines() == said, "the same warnings"


def _markdown(text: str) -> str:
    """*text* with its title and capitals lines as Markdown headings."""
    lines = text.splitlines()
    return "\n".join(
        f"## {line}"
        if i == 0 or line.strip() in {"Preamble", "PREAMBLE"} or line.isupper()
        else line
        for i, line in enumerate(lines)
    )


@pytest.mark.parametrize(
    "license_id", ["LGPL-2.1-only", "AGPL-3.0-only", "GPL-3.0-only"]
)
def test_a_full_gnu_text_states_no_grant(
    tmp_path: Path, license_id: str, given: GivenWarnings
) -> None:
    """A whole GNU text the content check misses (here as Markdown) is still
    a licence text in a ``LICENSE.md``: the sample notice of its "How to
    Apply" appendix, and its terms on later versions, state no grant."""
    record = json.loads(
        (FIXTURES / "license-text-long" / f"{license_id}.json").read_text("utf-8")
    )
    text = _markdown(record["license_text"])
    assert not is_pure_license_text(None, text), "the content check misses it"
    assert grants(text), "its appendix holds an 'or later' phrase"
    path = tmp_path / "LICENSE.md"
    path.write_text(text, "utf-8")
    top = long_text_detector().detect(file_path=path)[0]
    assert (top["expression"], top["variant_stated"]) == (license_id, False)
    assert "variant not stated" in given.conditions()
