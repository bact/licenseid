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
from licenseid.noticegrants import held_to_notice
from licenseid.types import InternalMatch

pytestmark = pytest.mark.filterwarnings("ignore::licenseid.LicenseIdWarning")

PROSE = (
    "This is a small chart library written for fun. It draws bars and lines on "
    "a page, reads its data from a file and writes the result to a picture. "
)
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


def test_only_a_word_of_the_name_is_judged() -> None:
    assert denies_name("MIT License, not Apache", {"apache"})
    assert not denies_name("MIT License, not Apache", {"mit"})


@pytest.mark.parametrize("part", ["not ", "under ", "before ", " ", "\n", "* "])
def test_the_time_is_linear(part: str) -> None:
    text = part * 20_000 + "MIT "
    start = time.monotonic()
    for _ in range(200):
        denied(text, len(text) - 4)
    assert time.monotonic() - start < slack(1.0)


@pytest.mark.parametrize(
    ("said", "kept"),
    [
        ("It is not under the GNU General Public License.", ["LGPL-3.0-only", "MIT"]),
        (
            "It uses the GNU General Public License.",
            ["GPL-3.0-only", "LGPL-3.0-only", "MIT"],
        ),
    ],
)
def test_a_denied_gnu_licence_leaves_only_texts_held(
    said: str, kept: list[str]
) -> None:
    ranked = [
        cast(InternalMatch, {"license_id": name, "exact": False, "coverage": part})
        for name, part in (("GPL-3.0-only", 0.01), ("LGPL-3.0-only", 0.9), ("MIT", 0.0))
    ]
    held = held_to_notice(ranked, said, is_pure=False)
    assert [match["license_id"] for match in held] == kept
