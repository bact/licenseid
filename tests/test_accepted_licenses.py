# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The licences a project accepts from its dependencies are not its own
(``licenseid.acceptedlicenses``): dinglehopper 0.11.0 (Apache-2.0) answered
LGPL-2.0-or-later by its list for liccheck."""

import json
import time
from collections.abc import Generator
from pathlib import Path

import pytest
from matcher_db import Lic, seeded_db
from timing import slack

from licenseid.acceptedlicenses import without_accepted_licenses
from licenseid.detector import LicenseDetector
from licenseid.normalize import normalize_text

LGPL = "GNU Lesser General Public License v2 or later (LGPLv2+)"
ABOUT = "A tool that reads the files of a folder and prints what it finds there"
HEAD = (
    f'[project]\nname = "demo"\ndescription = "{ABOUT}"\n'
    'license = {file = "LICENSE"}\n\n'
)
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
    for path in seeded_db("test_accepted_licenses", rows):
        yield LicenseDetector(path)


NAMES = ";".join(ACCEPTED)


@pytest.mark.parametrize(
    ("before", "setting", "value"),
    [
        (f"{HEAD}[tool.liccheck]\n", "authorized_licenses", f" = {ARRAY}"),
        (f"{HEAD}[tool]\nliccheck.", "unauthorized_licenses", f" = {ARRAY}"),
        (f"{HEAD}[tool.licensecheck]\n", "only_licenses", f" = {ARRAY}"),
        (f'{HEAD}[tool."pip-licenses"]\n', "allow-only", f' = "{NAMES}"'),
        (f"# {ABOUT}\n[Licenses]\n", "authorized_licenses", f":{LINES}"),
        (
            f'{{"about": "{ABOUT}", "tool": {{"licensecheck": {{"',
            "only_licenses",
            f'": {ARRAY}}}}}}}',
        ),
        (
            f"# {ABOUT}\n[testenv]\ncommands = pip-licenses ",
            "--allow-only",
            f'="{NAMES}"',
        ),
        (f"# {ABOUT}\n[testenv]\ncommands = pip-licenses ", "--fail-on", f" '{NAMES}'"),
    ],
)
def test_an_accepted_licence_is_no_answer(
    detector: LicenseDetector, before: str, setting: str, value: str
) -> None:
    """In the settings of a licence checker; under another name it is one."""
    assert not detector.detect(text=before + setting + value)
    (found, *_) = detector.detect(text=f"{before}other{value}")
    assert found["expression"] == "LGPL-2.0-or-later"


@pytest.mark.parametrize(
    "shape",
    [
        '{list}[project]\nname = "demo"\nlicense = "MIT"\n',
        "{list}# SPDX-License-Identifier: MIT\n[tool.x]\ny = 1\n",
        "# License: MIT\n{head}{list}",  # short without the list
        '{list}license = "mit"\n',  # licensecheck's own setting
    ],
)
def test_what_the_project_declares_stands(
    detector: LicenseDetector, shape: str
) -> None:
    """Beside the list too: only the list is left out."""
    accepted = f"[tool.licensecheck]\nonly_licenses = {ARRAY}\n"
    text = shape.format(list=accepted, head=HEAD)
    assert detector.detect(text=text)[0]["expression"] == "MIT"


@pytest.mark.parametrize(
    ("text", "left"),
    [
        ('only_licenses = ["A", # b [1]\n "C"] # d\ne\n', "only_licenses # d\ne\n"),
        ('"fail_licenses": ["A"], "b": 1', 'fail_licenses, "b": 1'),
        ("ignore_licenses='A' # b", "ignore_licenses # b"),
        ("fail-on: \r\n B\r\n\r\n\tC\r\nD", "fail-on\r\nD"),
        ("  fail-on: A\n    B\n  license: C\n", "  fail-on\n  license: C\n"),
        ("fail-on: A\n  B\n\n  C\n", "fail-on\n\n  C\n"),
        ("fail-on: A\r\n  B\n \n  C\n", "fail-on\n \n  C\n"),
        ("\tfail-on:\n\t# b\n", "\tfail-on\n\t# b\n"),
        ("x: {fail-on: A}\n  b: C", "x: {fail-on\n  b: C"),
        ('"fail_licenses":null,"b":1', 'fail_licenses,"b":1'),
        ('["--fail-on=A B;C", "D"]', '["--fail-on", "D"]'),
        ("x --fail-on=A y", "x --fail-on y"),
        ("'--fail-on=\"A B\" y'", "'--fail-on y'"),
        ('["--fail-on", "A B", "D"]', '["--fail-on, "D"]'),
        ("allow-only =\rA", "allow-only\rA"),
        ("only_licenses = [A\n B\nC", "only_licenses\nC"),  # never closed
        ('"x --allow-only=\\"A B\\" y"', '"x --allow-only y"'),
        ("x --fail-on A y\n  B", "x --fail-on y\n  B"),
        ("x --fail-on=A;B\n  C", "x --fail-on\n  C"),
        # Another name, and a name with no value.
        ("my_only_licenses = A", "my_only_licenses = A"),
        ("fail-on-severity: A", "fail-on-severity: A"),
        ("--allow-only-x A", "--allow-only-x A"),
        ("allow-only A", "allow-only A"),
        ("the only_licenses setting", "the only_licenses setting"),
        ("", ""),
    ],
)
def test_the_lists_left_out(text: str, left: str) -> None:
    """The list alone, in each format."""
    assert without_accepted_licenses(text).replace('"fail', "fail") == left


@pytest.mark.parametrize(
    "text",
    [
        "allow-only" + " " * 200_000,
        "allow-only = " * 20_000,
        "only_licenses = [" * 20_000,
        "only_licenses = [[]" * 20_000,
        "--allow-only '" * 20_000,
        "fail-on:" + "\n " * 100_000 + "x",
    ],
    ids=["spaces", "keys", "arrays", "pairs", "strings", "lines"],
)
def test_the_reader_is_linear(text: str) -> None:
    """One long line, and many of each form."""
    start = time.perf_counter()
    without_accepted_licenses(text)
    assert time.perf_counter() - start < slack(0.5)
