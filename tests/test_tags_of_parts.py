# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A tag deep in a long file of the licences of bundled works (matplotlib's
``LICENSE``, Node's, Rust's ``COPYRIGHT``) is of a part: no answer for the
whole file from it."""
# pylint: disable=missing-function-docstring

import json
from pathlib import Path

import pytest
from template_texts import template_texts_db

from licenseid.detector import LicenseDetector

SHORT_TEXTS = Path(__file__).parent / "fixtures" / "license-text-short"
TAG = "SPDX-License-Identifier: {}\n"
MIT = TAG.format("MIT")
ISC = TAG.format("ISC")
IDS = ("GPL-3.0-or-later", "ISC", "MIT")
GPL = TAG.format("GPL-3.0-or-later")

ISC_TEXT = json.loads((SHORT_TEXTS / "ISC.json").read_text(encoding="utf-8"))[
    "license_text"
]


@pytest.fixture(name="detector", scope="module")
def _detector(tmp_path_factory: pytest.TempPathFactory) -> LicenseDetector:
    made = template_texts_db(tmp_path_factory.mktemp("p"), IDS)
    return LicenseDetector(str(made))


def _filler(count: int) -> str:
    """*count* words, ten a line."""
    lines = [f"w{n} " * 10 for n in range(count // 10)]
    return "\n".join([*lines, "x " * (count % 10)]) + "\n"


def _answer(detector: LicenseDetector, text: str) -> tuple[str | None, str] | None:
    found = detector.detect(text=text)
    if not found or found[0]["score"] < 0.85:
        return None
    return found[0]["expression"], found[0]["method"]


# A tag is two words.
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (_filler(200) + MIT + _filler(7299), ("MIT", "tag")),  # in the opening
        (_filler(201) + MIT + _filler(7298), None),  # 7,501 words
        (_filler(201) + MIT + _filler(7297), ("MIT", "tag")),  # 7,500 words
        (_filler(7500) + MIT, None),
        (_filler(4000) + MIT + _filler(4000) + ISC, None),
        # A tag in the opening is of the whole: all tags are read.
        (MIT + _filler(8000), ("MIT", "tag")),
        (MIT + _filler(8000) + MIT, ("MIT", "tag")),
        # As long as the GPL's text (5,644 words), its own tag after it.
        (_filler(5644) + GPL, ("GPL-3.0-or-later", "tag")),
        # Nothing else answers: it may be of a part as well.
        (_filler(8000) + GPL + "\nThe parser is under the MIT License.\n", None),
        (_filler(8000) + "\nLicense: MIT\n\n" + GPL, None),
        (_filler(300) + GPL + _filler(8000) + ISC_TEXT, None),
    ],
    ids=[
        "opening",
        "past",
        "short",
        "end",
        "several",
        "first",
        "both",
        "gpl",
        "prose",
        "field",
        "text",
    ],
)
def test_where_the_first_tag_stands(
    detector: LicenseDetector, text: str, expected: tuple[str, str] | None
) -> None:
    assert _answer(detector, text) == expected


def test_a_manifest_field_still_answers(detector: LicenseDetector) -> None:
    """The field of a ``package.json`` is of the whole package."""
    note = _filler(8000).replace("\n", " ") + GPL.strip()
    text = json.dumps({"name": "a", "license": "ISC", "note": note})
    assert _answer(detector, text) == ("ISC", "field")
