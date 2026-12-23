# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""An "Alternatively" paragraph inside the licence text it is offered
beside (a kernel BSD text with the GPL between its conditions and its
disclaimer): ``choicelines.without_alternative`` and ``detect()``."""
# pylint: disable=missing-function-docstring

import pytest
from choice_helpers import GPL
from conftest import GivenWarnings
from template_texts import long_text, template_texts_db

from licenseid.choicelines import foreword, without_alternative
from licenseid.detector import LicenseDetector

IDS = ("BSD-3-Clause", "GPL-2.0-only", "GPL-2.0-or-later", "MIT")
TIPC = (
    " * Alternatively, this software may be distributed under the terms of the\n"
    f' * {GPL} ("GPL") version 2 as published by the Free\n'
    " * Software Foundation."
)
FREESCALE = (
    " * ALTERNATIVELY, this software may be distributed under the terms of the\n"
    f' * {GPL} ("GPL") as published by the Free Software\n'
    " * Foundation, either version 2 of that License or (at your option) any\n"
    " * later version."
)


@pytest.fixture(name="detector", scope="module")
def _detector(tmp_path_factory: pytest.TempPathFactory) -> LicenseDetector:
    return LicenseDetector(str(template_texts_db(tmp_path_factory.mktemp("i"), IDS)))


def _comment(text: str) -> str:
    return "\n".join(f" * {line}".rstrip() for line in text.splitlines())


def _inside(alternative: str, title: str = "", license_id: str = "BSD-3-Clause") -> str:
    """A kernel comment: a title, a copyright line, the text with
    *alternative* between its conditions and its disclaimer."""
    text = long_text(license_id)
    cut = text.index("THIS SOFTWARE IS PROVIDED")
    head = f" * {title}\n *\n" if title else ""
    return (
        f"/*\n{head} * Copyright (c) 2012 Foo Inc.\n *\n"
        f"{_comment(text[:cut])}\n *\n{alternative}\n *\n{_comment(text[cut:])}\n */"
    )


def _answer(detector: LicenseDetector, text: str) -> list[str]:
    return [r["expression"] for r in detector.detect(text=text)]


@pytest.mark.parametrize(
    ("alternative", "title", "expected"),
    [
        (TIPC, "", "BSD-3-Clause OR GPL-2.0-only"),
        (FREESCALE, "B4420DS Device Tree Source", "BSD-3-Clause OR GPL-2.0-or-later"),
        (
            FREESCALE,
            "B4420 Silicon/SoC Device Tree Source (post include)",
            "BSD-3-Clause OR GPL-2.0-or-later",
        ),
        (
            FREESCALE,
            "QorIQ FMan v3 1g port 0 device tree stub [ controller @ offset 0x400000 ]",
            "BSD-3-Clause OR GPL-2.0-or-later",
        ),
    ],
    ids=["tipc", "title", "include", "long-title"],
)
def test_detect_an_alternative_inside_its_text(
    detector: LicenseDetector,
    given: GivenWarnings,
    alternative: str,
    title: str,
    expected: str,
) -> None:
    assert _answer(detector, _inside(alternative, title)) == [expected]
    assert given.conditions() <= {"variant not stated"}


@pytest.mark.parametrize(
    "title",
    [
        "The Acme widget toolkit ships a copy of a compression library",
        "This product includes code from libfoo",
        "Parts of this driver come from libfoo under the MIT license",
        "This driver is based on work by Foo Inc and Bar Ltd",
        "Foo Ethernet driver, GPLv2 only, see COPYING for details",
        "Firmware blobs in this file are NOT covered by this notice",
        "Foo Ethernet driver released as GPLv2 per Foo Inc agreement",
        "Firmware tables in this driver are not covered here at all",
    ],
    ids=[
        "article",
        "includes",
        "part",
        "based-on",
        "gpl-only",
        "notice",
        "gpl",
        "covered",
    ],
)
def test_detect_an_alternative_inside_a_part_s_text_is_no_choice(
    detector: LicenseDetector, title: str
) -> None:
    assert not _answer(detector, _inside(TIPC, title))


def test_detect_two_alternatives_inside_a_text_is_no_choice(
    detector: LicenseDetector,
) -> None:
    text = _inside(f"{TIPC}\n *\n{FREESCALE}")
    assert not _answer(detector, text)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("A\n\nAlternatively, B.\n\nC", "A\n\nC"),
        ("A\n *\n * ALTERNATIVELY, B.\n *\n * C", "A\n *\n * C"),
        ("A\n *\n *\n * Alternatively, B.\n *\n * C", "A\n *\n * C"),
        ("A\n\n\n\nAlternatively, B.\n\nC", "A\n\nC"),
        ("Alternatively, B.\n\nC", None),  # the first paragraph
        ("A\n\nAlternatively, B.", None),  # the last: after its text
        ("A\n\nAlternatively, B.\n *\n */", None),  # marks only after it
        ("A\n\nAlternatively, B.\n\nC\n\nAlternatively, D.\n\nE", None),
        ("A\n\nIn the alternative, B.\n\nC", None),
        ("A\n\nAlternativelyB.\n\nC", None),
    ],
    ids=[
        "plain",
        "comment",
        "two-blanks",
        "two-plain-blanks",
        "first",
        "last",
        "marks-after",
        "two",
        "other-words",
        "glued",
    ],
)
def test_without_alternative(text: str, expected: str | None) -> None:
    assert without_alternative(text) == expected


@pytest.mark.parametrize(
    ("title", "signed", "dropped"),
    [
        ("Foo driver", False, True),
        ("B4420 Silicon/SoC Device Tree Source (post include)", True, True),
        ("PMC-Sierra SPC 8001 SAS/SATA based host adapters driver", True, True),
        ("foo.c - the Foo SoC Ethernet driver v1.2", False, True),
        ("Device tree for boards based on Foo SoC", False, True),
        ("one two three four five six seven eight nine", False, False),
        ("one two three four five six seven eight nine", True, True),
        (
            "QorIQ FMan v3 1g port 0 device tree stub [ controller @ offset 0x4 ]",
            True,
            True,
        ),
        (
            "one two three four five six seven eight nine ten eleven twelve 13",
            True,
            False,
        ),
        ("The Acme widget toolkit ships a copy of a compression library", True, False),
    ],
    ids=[
        "short",
        "include",
        "based",
        "dotted",
        "based-on-short",
        "nine",
        "nine-signed",
        "marks",
        "thirteen",
        "article",
    ],
)
def test_a_title_above_a_copyright_line(
    title: str, signed: bool, dropped: bool
) -> None:
    byline = "Copyright (c) 2012 Foo Inc.\n" if signed else "Foo Inc. ships it.\n"
    words = foreword(f"{title}\n{byline}Alternatively", len(title) + len(byline) + 1)
    # A signing line is dropped too; the other byline stays.
    assert (len(words.splitlines()) == (0 if signed else 1)) is dropped
