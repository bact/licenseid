# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``detect()`` on "either of the following licenses:" and the two texts
after it, real List texts (``choicematch``, roadmap item 91)."""
# pylint: disable=missing-function-docstring

import pytest
from template_texts import long_text, template_texts_db

from licenseid.detector import LicenseDetector

IDS = ("BSD-3-Clause", "ISC", "MIT")
EITHER = "This software is available under either of the following licenses:"
MIT, ISC, BSD = long_text("MIT"), long_text("ISC"), long_text("BSD-3-Clause")


@pytest.fixture(name="detector", scope="module")
def _detector(tmp_path_factory: pytest.TempPathFactory) -> LicenseDetector:
    return LicenseDetector(str(template_texts_db(tmp_path_factory.mktemp("f"), IDS)))


def _answer(detector: LicenseDetector, *paragraphs: str) -> list[str]:
    text = "\n\n".join((EITHER, *paragraphs))
    return [r["expression"] for r in detector.detect(text=text)][:1]


@pytest.mark.parametrize(
    ("paragraphs", "expected"),
    [
        ((MIT, ISC), "ISC OR MIT"),
        ((ISC, MIT), "ISC OR MIT"),
        ((MIT, BSD), "BSD-3-Clause OR MIT"),
        (("The MIT License", MIT, "The ISC License", ISC), "ISC OR MIT"),
        (("1. MIT License:", MIT, "2. ISC License:", ISC), "ISC OR MIT"),
        (("1. MIT:", MIT, "2. BSD-3-Clause:", BSD), "BSD-3-Clause OR MIT"),
        ((MIT, "-----", ISC), "ISC OR MIT"),
        ((MIT, "2.", ISC), "ISC OR MIT"),
        ((MIT, "Copyright (c) 2020 Alice Smith", ISC), "ISC OR MIT"),
    ],
)
def test_the_two_texts_that_follow_are_the_choice(
    detector: LicenseDetector, paragraphs: tuple[str, ...], expected: str
) -> None:
    assert _answer(detector, *paragraphs) == [expected]


@pytest.mark.parametrize(
    "paragraphs",
    [
        (MIT, "libbar:", ISC),  # a part's text
        (MIT, "This product bundles libbar, under:", ISC),
        (MIT, "libbar license", ISC),
        (MIT, "The libfoo license is as follows.", ISC),
        (MIT, "The ISC license applies to the documentation only.", ISC),
        (MIT, "Exception: neither license covers the fonts.", ISC),
        (MIT, "The parser is excluded from the above copyright notice terms.", ISC),
        (MIT, "Copyright 2020 Foo, applies to the vendor directory", ISC),
        (MIT, "Author: Foo, the parser is GPL version 3", ISC),
        (MIT, "3. BSD-3-Clause:", ISC),
        ("Except src/libfoo", MIT, ISC),
        ("Non-commercial use only", MIT, ISC),
        (MIT, ISC, "libfoo license"),
        (MIT, ISC, "Contact: foo, the tools directory is GPL version 3"),
        (MIT, ISC, "The GUI is proprietary and may not be copied."),
        (MIT, ISC, "Commercial licenses:"),
        (MIT, ISC, BSD),  # three
    ],
)
def test_anything_else_after_it_gives_none(
    detector: LicenseDetector, paragraphs: tuple[str, ...]
) -> None:
    assert not _answer(detector, *paragraphs)


def test_a_long_input_is_not_read_for_two_texts(detector: LicenseDetector) -> None:
    # Past ``FOREWORD_REACH`` characters; a rule holds no word.
    assert _answer(detector, MIT, "-" * 90_000, ISC) == ["ISC OR MIT"]
    assert not _answer(detector, MIT, "-" * 100_000, ISC)
