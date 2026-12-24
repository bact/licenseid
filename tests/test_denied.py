# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A licence that a text denies, or names for the past, is no answer
(``licenseid.denied``), in a short input, in prose and under a heading."""
# pylint: disable=missing-function-docstring,redefined-outer-name

import time
from typing import cast

import pytest
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from template_texts import long_text, template_texts_db
from timing import slack

from licenseid.database import LicenseDatabase
from licenseid.denied import denied, denies_name
from licenseid.detector import LicenseDetector
from licenseid.noticegrants import held_off_denied
from licenseid.types import CandidateMatch, InternalMatch

pytestmark = pytest.mark.filterwarnings("ignore::licenseid.LicenseIdWarning")

PROSE = (
    "This is a small chart library written for fun. It draws bars and lines on "
    "a page, reads its data from a file and writes the result to a picture. "
)
APACHE = "Apache-2.0"
LAYOUTS = {
    "short": "{}",
    "prose": PROSE + "{}",
    "heading": "# Foo\n\n" + PROSE + "\n\n## License\n\n{}\n",
}


@pytest.fixture(name="detector")
def _detector(bundle_db: LicenseDatabase) -> LicenseDetector:
    return LicenseDetector(bundle_db.db_path)


def _answers(detector: LicenseDetector, text: str) -> list[str | None]:
    """The answers that the default threshold of the CLI prints."""
    return [
        found["expression"]
        for found in detector.detect(text=text)
        if found["score"] >= 0.85
    ]


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize(
    "said",
    [
        "This software is not licensed under the MIT License.",
        "This software is no longer licensed under the MIT License.",
        "This isn't released under the MIT License.",
        "It is neither licensed nor distributed under the MIT License.",
        "This software is not relicensed under the MIT License.",
        "This software was originally released under the MIT License.",
        "Before 1.1, the package was licensed under the MIT License.",
        "This software is not, and never was, licensed under the MIT License.",
        "This software is not (yet) licensed under the MIT License.",
        "Older versions were licensed under the MIT License.",
        "In the past, Foo was licensed under the MIT License.",
        "You may not redistribute it and/or modify it under the MIT License.",
        "It was never released under the Apache License 2.0.",
        "Not licensed under GPL 2.0",
        "It is not under the terms of the GNU General Public License v3.0.",
        "It is not licensed under the GNU GPL version 3 or later.",
    ],
)
def test_a_denied_licence_is_no_answer(
    detector: LicenseDetector, layout: str, said: str
) -> None:
    assert _answers(detector, LAYOUTS[layout].format(said)) == []


@pytest.mark.parametrize("layout", LAYOUTS)
@pytest.mark.parametrize(
    "said",
    [
        "This software is licensed under the MIT License.",
        "This software is not only licensed under the MIT License.",
        "This is not a fork. It is licensed under the MIT License.",
        "Foo is not affiliated with Bar, licensed under the MIT License.",
        "This software was released under the MIT License.",
        "Read this before use. It was released under the MIT License.",
        "Originally written by Jane Doe. Licensed under the MIT License.",
        "Originally developed by Jane Doe and licensed under the MIT License.",
        "If not stated otherwise, licensed under the MIT License.",
    ],
)
def test_other_words_deny_nothing(
    detector: LicenseDetector, layout: str, said: str
) -> None:
    assert _answers(detector, LAYOUTS[layout].format(said))[0] == "MIT"


@pytest.mark.parametrize(
    "text",
    [
        "This is not the MIT License.",
        "no longer MIT",
        "Not under the MIT License",
        "It is not covered by the MIT license.",
        "This is not\nlicensed under the MIT License.",
        "It is not released under the\nMIT License",
        "# This file is not\n# licensed under the MIT License.",
        "It is **not** licensed under the `MIT` License.",
    ],
)
def test_every_way_to_write_it(detector: LicenseDetector, text: str) -> None:
    for layout in ("short", "heading"):
        assert _answers(detector, LAYOUTS[layout].format(text)) == []


def test_another_licence_still_answers(detector: LicenseDetector) -> None:
    text = "It is no longer licensed under the MIT License. "
    now = "It is licensed under the Apache License 2.0."
    assert _answers(detector, PROSE + text + now) == ["Apache-2.0"]


def test_a_text_held_whole_still_answers(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    folder = tmp_path_factory.mktemp("held")
    detector = LicenseDetector(str(template_texts_db(folder, ("GPL-3.0-only",))))
    said = "This is not licensed under the GNU Lesser General Public License v3.\n\n"
    text = PROSE + "\n\n" + said + long_text("GPL-3.0-only")
    assert _answers(detector, text) == ["GPL-3.0-only"]


@pytest.mark.parametrize(
    ("before", "expected"),
    [
        ("is not ", True),
        ("not licensed under the terms of the ", True),
        ("isn\u2019t under the ", True),
        ("knot under the ", False),
        ("not only under the ", False),
        ("not. Under the ", False),
        ("not yet\n\nUnder the ", False),
        ("# not\n#\n# under the ", False),
        ("Before use, note it was under the ", False),
        ("Versions before 2.0 are under the ", True),
        ("Up to version 1.x, it was under the ", True),
        ("It was once under the ", True),
        ("Foo is free. Until 2.0 it was under the ", True),
        ("- fast\n- Prior to 2020 Foo was under the ", True),
        ("All previous releases of Foo were under the ", True),
        ("It supports up to 100 users and is under the ", False),
        ("Up to 100 users, and it is under the ", False),
        ("Up to 100 users and it was under the ", False),
        ("It works with Python before 3.10 and was under the ", False),
        ("Compatible with previous versions, and is under the ", False),
        ("This and all previous versions are under the ", False),
        ("Versions before 2.0 are GPL, later versions are under the ", False),
        ("In the past, Foo was closed, now it is under the ", False),
        ("- Up to 4 cores\n- Is under the ", False),
        ("x" * 190 + " before 1.1 it was under the ", False),
        ("It is not released (under the ", False),
        ("not, under the ", False),
        ("previously licensed under the ", True),
        ("formerly under the ", True),
        ("initially released under the ", True),
        ("It used to be under the ", True),
        ("under neither the ", True),
        ("under neither GNU nor ", True),
        ("not licensed under the GNU ", True),
        ("Until 2.0. It was under the ", False),
        ("not re", True),  # the verb read from the middle of "relicensed"
        ("", False),
    ],
)
def test_the_words_before(before: str, expected: bool) -> None:
    assert denied(before + "MIT", len(before)) is expected


@pytest.mark.parametrize(
    ("text", "name", "expected"),
    [
        ("MIT License, not Apache", {"apache"}, True),
        ("MIT License, not Apache", {"mit"}, False),
        ("GNU GPL v3. Not the GNU Affero GPL", {"gnu", "gpl"}, False),
        ("Not the GNU Affero GPL. GNU GPL v3", {"gnu", "gpl"}, False),
        ("Not the GNU Affero GPL, GNU GPL v3", {"gnu", "affero", "gpl"}, True),
        ("Not the GNU GPL v3", {"gnu", "gpl"}, True),
        ("not the Apache but the MIT license", {"mit"}, False),
        ("not the MIT Expat but the MIT license", {"mit"}, False),
        ("MIT License", {"mit"}, False),
        ("Not under the MIT License, see https://spdx.org/MIT", {"mit"}, True),
    ],
)
def test_only_a_name_denied_wherever_it_stands(
    text: str, name: set[str], expected: bool
) -> None:
    assert denies_name(text, name) is expected


@pytest.mark.parametrize("part", ["not ", "under ", "before ", " ", "\n", "* "])
def test_the_time_is_linear(part: str) -> None:
    text = part * 20_000 + "MIT "
    start = time.monotonic()
    for _ in range(200):
        denied(text, len(text) - 4)
    assert time.monotonic() - start < slack(1.0)


@pytest.mark.parametrize(
    ("said", "stated", "kept"),
    [
        ("It is not under the GNU General Public License.", set(), "LM"),
        ("It is not under the GNU General Public License.", {"GPL-3.0-only"}, "GLM"),
        ("It uses the GNU General Public License.", set(), "GLM"),
        ("Not the GNU General Public License. GNU Lesser General Public License",
         set(), "GLM"),
    ],
)  # fmt: skip
def test_a_denied_gnu_licence_leaves_texts_held_and_stated(
    said: str, stated: set[str], kept: str
) -> None:
    ranked = [
        cast(InternalMatch, {"license_id": name, "exact": False, "coverage": part})
        for name, part in (("GPL-3.0-only", 0.01), ("LGPL-3.0-only", 0.9), ("MIT", 0.0))
    ]
    marked = [cast(CandidateMatch, {"license_id": name}) for name in stated]
    held = held_off_denied(ranked, said, marked)
    assert "".join(match["license_id"][0] for match in held) == kept


@pytest.mark.parametrize(
    ("text", "answer"),
    [
        ("It is not an Apache project. Licensed under the Apache License 2.0.", APACHE),
        ("Mozilla Public License 2.0. This is not a Mozilla project.", "MPL-2.0"),
        ("MIT License. The logo is not covered by the MIT License.", "MIT"),
        ("The logo is not covered by the MIT License. It is under the MIT License.",
         "MIT"),
        ("MIT License (not MIT-0)", "MIT"),
        ('Foo (formerly "MIT Scheme") is licensed under the MIT License', "MIT"),
        ("- Windows: no\n- macOS: not yet\n\nReleased under the MIT License", "MIT"),
        ("Before you use this, note that it was released under the MIT License.",
         "MIT"),
        ("Until 2020 this was not published and is now released under the MIT License.",
         "MIT"),
    ],
)  # fmt: skip
def test_a_denial_beside_a_grant_takes_nothing(
    detector: LicenseDetector, text: str, answer: str
) -> None:
    assert _answers(detector, text)[0] == answer


@pytest.mark.parametrize(
    ("said", "answer"),
    [
        ("License: GPL-3.0-or-later\n\nThe logo is not covered by {}.",
         "GPL-3.0-or-later"),
        ("## License\n\nLGPL-2.1-or-later\n\nPlugins need not be licensed under {}.",
         "LGPL-2.1-or-later"),
        ("It is not licensed under {}.\n\nLicense: LGPL-3.0-or-later",
         "LGPL-3.0-or-later"),
    ],
)  # fmt: skip
def test_a_stated_gnu_licence_beside_a_denied_one(
    detector: LicenseDetector, said: str, answer: str
) -> None:
    text = PROSE + "\n\n" + said.format("the GNU General Public License")
    assert _answers(detector, text)[0] == answer
