# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The licences a project accepts from its dependencies are not its own
(``licenseid.policysections``): dinglehopper 0.11.0 (Apache-2.0) answered
LGPL-2.0-or-later by its list for liccheck."""

import json
import time
from collections.abc import Generator
from pathlib import Path

import pytest
from matcher_db import Lic, seeded_db
from timing import slack

from licenseid.detector import LicenseDetector
from licenseid.normalize import normalize_text
from licenseid.policysections import without_policy_sections

LGPL = "GNU Lesser General Public License v2 or later (LGPLv2+)"
HEAD = '[project]\nname = "demo"\nlicense = {file = "LICENSE"}\n\n'
ACCEPTED = (
    "Apache Software License",
    "BSD License",
    LGPL,
    "ISC License (ISCL)",
    "MIT License",
    "Mozilla Public License 2.0 (MPL 2.0)",
    "Python Software Foundation License",
)
ARRAY = "[\n" + "".join(f'  "{name}",\n' for name in ACCEPTED) + "]"
LINES = "".join(f"\n    {name}" for name in ACCEPTED)
NOTICE = """# This library is free software; you can redistribute it and/or
# modify it under the terms of the GNU Library General Public License as
# published by the Free Software Foundation; either version 2 of the License,
# or (at your option) any later version.
"""
TEXT = Path(__file__).parent / "fixtures/license-text-long/LGPL-2.0-or-later.json"


@pytest.fixture(name="detector", scope="module")
def _detector() -> Generator[LicenseDetector, None, None]:
    words = normalize_text(json.loads(TEXT.read_text("utf-8"))["license_text"])
    name = "GNU Library General Public License v2"
    rows = [
        Lic("LGPL-2.0-only", f"{name} only", search_text=words),
        Lic("LGPL-2.0-or-later", f"{name} or later", search_text=words),
        Lic("MIT", "MIT License"),
    ]
    for path in seeded_db("test_policy_sections", rows):
        yield LicenseDetector(path)


@pytest.mark.parametrize(
    ("before", "section"),
    [
        (HEAD, f"[tool.liccheck]\nauthorized_licenses = {ARRAY}\n"),
        (HEAD, f"[tool.licensecheck]\nonly_licenses = {ARRAY}\n"),
        (HEAD, f'[tool.pip-licenses]\nallow-only = "{";".join(ACCEPTED)}"\n'),
        ("", f"[Licenses]\nauthorized_licenses:{LINES}\n"),
        ("[metadata]\nname = x\n\n", f"[liccheck]\nauthorized_licenses ={LINES}\n"),
    ],
    ids=["liccheck", "licensecheck", "pip-licenses", "liccheck.ini", "setup.cfg"],
)
def test_an_accepted_licence_is_no_answer(
    detector: LicenseDetector, before: str, section: str
) -> None:
    """Of any licence checker; the same words elsewhere are a notice."""
    assert not detector.detect(text=before + section)
    other = section[section.index("\n") :]
    (found, *_) = detector.detect(text=f"{before}[other]{other}")
    assert found["expression"] == "LGPL-2.0-or-later"


def test_what_the_project_declares_stands(detector: LicenseDetector) -> None:
    """In a field of its own, or in a comment at the head of the file."""
    section = f"[tool.liccheck]\nauthorized_licenses = {ARRAY}\n\n"
    field = section + '[project]\nname = "demo"\nlicense = "MIT"\n'
    assert detector.detect(text=field)[0]["expression"] == "MIT"
    assert (
        detector.detect(text=f"{NOTICE}\n{HEAD}{section}")[0]["expression"]
        == "LGPL-2.0-or-later"
    )


def test_a_text_that_is_no_manifest_keeps_its_sections(
    detector: LicenseDetector,
) -> None:
    """A heading in brackets stands in prose too."""
    text = f"A readme of the project.\n\n[licenses]{LINES}\n"
    assert detector.detect(text=text)[0]["expression"] == "LGPL-2.0-or-later"


@pytest.mark.parametrize(
    ("text", "left"),
    [
        (
            "[a]\nx = 1\n[tool.liccheck]\ny = 2\n[b]\nz = 3\n",
            "[a]\nx = 1\n[b]\nz = 3\n",
        ),
        ("[tool.liccheck]\ny\n[tool.liccheck.authorized_packages]\nz\n[[b]]", "[[b]]"),
        ("[ Licenses ] ; note\ny\n  [b] # note\n", "  [b] # note\n"),
        ("[a]\r\n[licenses]\r\nx\r\n[b]\r\n", "[a]\r\n[b]\r\n"),
        ("[a]\r[licenses]\rx\r[b]\r", "[a]\r[b]\r"),
        # An array is no header, nor is a header inside a line.
        ('[licenses]\nallow = [\n  ["MIT"],\n]\n', ""),
        ("x [licenses]\ny\n", "x [licenses]\ny\n"),
        ("[licenses] x\ny\n", "[licenses] x\ny\n"),
        # Another table, the name only in part of its own.
        ("[tool.liccheckers]\ny\n", "[tool.liccheckers]\ny\n"),
        ("[my.licenses]\ny\n", "[my.licenses]\ny\n"),
        ("", ""),
    ],
)
def test_the_sections_left_out(text: str, left: str) -> None:
    """From the header to the next one, whatever ends a line."""
    assert without_policy_sections(text) == left


@pytest.mark.parametrize(
    "text",
    [
        "[licenses]\n" * 20_000,
        "[licenses." + "." * 200_000,
        "[licenses]" + " " * 200_000,
    ],
    ids=["headers", "dots", "spaces"],
)
def test_the_reader_is_linear(text: str) -> None:
    """Of many headers, and of one long line."""
    start = time.perf_counter()
    without_policy_sections(text)
    assert time.perf_counter() - start < slack(0.5)
