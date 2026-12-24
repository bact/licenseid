# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``detect()`` on a choice of licences stated in prose (roadmap item 91),
with real List texts (``choicematch``)."""
# pylint: disable=missing-function-docstring

import textwrap
from pathlib import Path

import pytest
from choice_helpers import GPL, KERNEL
from conftest import GivenWarnings
from template_texts import long_text, template_texts_db

from licenseid import choicematch
from licenseid.choicematch import list_name
from licenseid.detector import LicenseDetector
from licenseid.types import DetectOptions

IDS = (
    "BSD-2-Clause",
    "BSD-3-Clause",
    "GPL-2.0-only",
    "GPL-2.0-or-later",
    "ISC",
    "MIT",
    "MPL-1.1",
    "WTFPL",
)


@pytest.fixture(name="detector", scope="module")
def _detector(tmp_path_factory: pytest.TempPathFactory) -> LicenseDetector:
    return LicenseDetector(str(template_texts_db(tmp_path_factory.mktemp("c"), IDS)))


def _answer(detector: LicenseDetector, text: str) -> list[str]:
    return [r["expression"] for r in detector.detect(text=text)]


def test_detect_two_texts_and_a_statement(detector: LicenseDetector) -> None:
    text = (
        "This software is dual-licensed under the ISC and MIT licenses.\n\n"
        f"{long_text('ISC')}\n\n{long_text('MIT')}"
    )
    (result,) = detector.detect(text=text)
    assert result["expression"] == "ISC OR MIT"
    assert result["texts"] == ["ISC", "MIT"]
    assert not result["exact"]


def test_detect_half_a_choice_is_none(detector: LicenseDetector) -> None:
    # "The BSD license" is no one licence; the ISC, only named, is one.
    text = "This software is dual-licensed under the {} and MIT licenses.\n\n"
    assert not _answer(detector, text.format("BSD") + long_text("MIT"))
    assert _answer(detector, text.format("ISC") + long_text("MIT")) == ["ISC OR MIT"]
    assert _answer(detector, long_text("MIT")) == ["MIT"]


def test_detect_the_kernel_header(
    detector: LicenseDetector, given: GivenWarnings
) -> None:
    text = f"{KERNEL}\n{long_text('BSD-3-Clause')}"
    assert _answer(detector, text)[:1] == ["BSD-3-Clause OR GPL-2.0-only"]
    assert "variant not stated" in given.conditions()


def test_detect_the_mpl_text_alone(detector: LicenseDetector) -> None:
    # Its Exhibit A says "Alternatively, the contents of this file may be
    # used under the terms of the _____ license": no choice of the input.
    assert _answer(detector, long_text("MPL-1.1"))[:1] == ["MPL-1.1"]


def test_detect_a_part_of_the_work_is_no_choice(detector: LicenseDetector) -> None:
    text = (
        "The examples of this package are dual licensed under the MIT and "
        f"ISC licenses.\n\n{long_text('MIT')}"
    )
    assert _answer(detector, text)[:1] == ["MIT"]


def test_detect_a_gnu_licence_of_a_part_is_no_party(
    detector: LicenseDetector,
) -> None:
    text = (
        "This software is dual licensed under the ISC and MIT licenses. The "
        f"bundled readline is licensed under the {GPL} version 2.\n\n"
        f"{long_text('MIT')}"
    )
    assert not _answer(detector, text)  # half of the choice: none


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        ({"exclude": ["MIT"]}, []),  # the other is half a choice: none
        ({"exclude": ["mit"]}, []),
        ({"exclude": ["X11"]}, ["ISC OR MIT"]),
        ({"only_spdx": False}, ["ISC OR MIT"]),
    ],
)
def test_detect_a_filter_takes_a_party_out(
    detector: LicenseDetector, options: DetectOptions, expected: list[str]
) -> None:
    text = (
        "This software is dual-licensed under the ISC and MIT licenses.\n\n"
        f"{long_text('ISC')}\n\n{long_text('MIT')}"
    )
    result = detector.detect(text=text, **options)
    assert [r["expression"] for r in result] == expected


def test_detect_a_third_party_notice_is_no_choice(
    detector: LicenseDetector,
) -> None:
    text = (
        f"{long_text('BSD-2-Clause')}\n\nThird-party software\n\nJSZip is dual "
        f"licensed under the MIT and GPLv3 licenses.\n\n{long_text('MIT')}"
    )
    assert "OR" not in " ".join(_answer(detector, text))


def test_detect_alternatively_after_a_gnu_grant(
    detector: LicenseDetector, given: GivenWarnings
) -> None:
    text = (
        f"This software may be distributed under the terms of the {GPL} "
        "version 2 as published by the Free Software Foundation.\n\n"
        "Alternatively, this software may be distributed under the terms of "
        f"the BSD license.\n\n{long_text('BSD-3-Clause')}"
    )
    assert _answer(detector, text)[:1] == ["BSD-3-Clause OR GPL-2.0-only"]
    assert "variant not stated" in given.conditions()


def test_the_list_name_is_the_database_s(detector: LicenseDetector) -> None:
    # The fixture's rows have made-up names: the name rule's rows are above.
    assert list_name(detector.db, "MPL-1.1") == "Name MPL-1.1"
    assert list_name(detector.db, "NOT-A-LICENSE") == ""


def test_detect_reads_a_file(detector: LicenseDetector, tmp_path: Path) -> None:
    path = tmp_path / "LICENSE"
    path.write_text(
        "This software is dual licensed under the MIT and WTFPL licenses.\n\n"
        f"{long_text('MIT')}\n\n{long_text('WTFPL')}",
        encoding="utf-8",
    )
    assert [r["expression"] for r in detector.detect(file_path=path)] == [
        "MIT OR WTFPL"
    ]


def test_detect_an_exception_text_held_is_no_choice(
    detector: LicenseDetector, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The choice may be of "ISC WITH an-exception": none.
    statement = "This software is dual licensed under the ISC and MIT licenses."
    text = f"{statement}\n\n{long_text('ISC')}\n\n{long_text('MIT')}"
    assert _answer(detector, text) == ["ISC OR MIT"]
    monkeypatch.setattr(choicematch, "input_exceptions", lambda *_: ["LLVM-exception"])
    assert _answer(detector, text) == []
    monkeypatch.setattr(choicematch, "input_exceptions", lambda *_: [])
    assert _answer(detector, text) == ["ISC OR MIT"]


# Thirty words of no licence.
LOREM = " ".join(f"word{n}" for n in range(30)) + "."

ALTERNATIVELY = (
    "Alternatively, this software may be distributed under the terms of the "
    f"{GPL} version 2."
)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # A text the statement leaves unnamed sits where it points ...
        (f"{KERNEL}\n{long_text('BSD-2-Clause')}", "BSD-2-Clause OR GPL-2.0-only"),
        (
            f"{long_text('BSD-3-Clause')}\n{ALTERNATIVELY}",
            "BSD-3-Clause OR GPL-2.0-only",
        ),
        # ... never elsewhere in the input: there it is of a part.
        (
            (
                "This program is available under either of the following licenses:"
                "\n\n * a commercial license from Acme Corp, or\n * the ISC license, "
                f"below.\n\n{long_text('ISC')}\n\nBundled code\n\n{long_text('MIT')}"
            ),
            None,
        ),
        (
            (
                "Redistribution of this software requires a commercial agreement "
                "with Acme Corp. Alternatively, this software may be distributed "
                f"under the terms of the ISC license.\n\n{long_text('ISC')}\n\n"
                f"The bundled libfoo:\n\n{long_text('MIT')}"
            ),
            None,
        ),
        # ... not after other words.
        (
            (
                "This software is dual licensed under the ISC license or the "
                f"following license:\n\n{LOREM}\n\n{long_text('MIT')}\n\n"
                f"{long_text('ISC')}"
            ),
            None,
        ),
        (f"{long_text('BSD-3-Clause')}\n\n{LOREM} {ALTERNATIVELY}", None),
    ],
    ids=[
        "pointed",
        "alternative",
        "pointed-elsewhere",
        "alternative-elsewhere",
        "pointed-later",
        "alternative-later",
    ],
)
def test_detect_a_text_left_unnamed_where_it_sits(
    detector: LicenseDetector, given: GivenWarnings, text: str, expected: str | None
) -> None:
    assert _answer(detector, text) == ([expected] if expected else [])
    assert given.conditions() == ({"variant not stated"} if expected else set())


@pytest.mark.parametrize(
    "lead",
    [
        "This product includes code from libfoo, under the following license:",
        "This product bundles libfoo, which is available under a BSD license.",
        "MyApp is licensed under the Apache License 2.0.",
        "# MyApp\n\nMyApp is licensed under ISC.\n\nsrc/crc32.c was taken from libfoo:",
        "MyApp\n\nPortions of this file are derived from libfoo by Foo Inc",
        "MyApp is licensed under the Apache License 2.0",
        "This product includes code from libfoo, under the following license",
        "The Acme widget toolkit ships a small copy of a compression library",
        "This product includes libfoo, distributed under the following conditions:",
        (
            "MyApp\n\nThe source code in vendor/libfoo is provided by the copyright "
            "holders as follows:"
        ),
        "The code in vendor/libfoo was contributed by Jane Roe <jr@example.com>:",
        "MyApp\n\nContact Foo Inc. for other licensing options.",
        "MyApp\n\nCommercial licenses: sales@example.com",
    ],
    ids=[
        "includes",
        "bundles",
        "grant-first",
        "taken-from",
        "no-stop",
        "first-line-grant",
        "first-line-includes",
        "first-line-long",
        "following-conditions",
        "copyright-holders",
        "contributed-by",
        "contact",
        "commercial",
    ],
)
def test_detect_an_alternative_to_a_part_s_text_is_no_choice(
    detector: LicenseDetector, lead: str
) -> None:
    # The text an "Alternatively" goes with is the part's that the words
    # before it name, not the work's.
    text = f"{lead}\n\nCopyright (c) 2005 Foo Inc.\n\n{long_text('BSD-3-Clause')}"
    assert not _answer(detector, f"{text}\n\n{ALTERNATIVELY}")


@pytest.mark.parametrize(
    "title",
    [
        "",
        "Foo driver\n",
        "/*\n * Foo driver\n *\n",
        "Foo driver\nhttps://www.example.com\n",
        "/*\n * Foo driver\n *\n * Author: John Smith <js@example.com>\n",
        " * Foo driver\n *\n * Written by John Smith\n *\tJane Roe <jr@example.com>\n",
    ],
    ids=["none", "title", "comment", "address", "author", "written-by"],
)
def test_detect_an_alternative_to_the_work_s_text(
    detector: LicenseDetector, given: GivenWarnings, title: str
) -> None:
    text = f"{title}Copyright (c) 2005 Foo Inc.\n\n{long_text('BSD-3-Clause')}"
    answer = _answer(detector, f"{text}\n\n{ALTERNATIVELY}")
    assert answer[:1] == ["BSD-3-Clause OR GPL-2.0-only"]
    assert "variant not stated" in given.conditions()


@pytest.mark.parametrize("width", [72, 76])
def test_detect_an_alternative_to_a_text_with_its_holder_named(
    detector: LicenseDetector, given: GivenWarnings, width: int
) -> None:
    # The holder's name for "the copyright holders": a wrapped line of it
    # ("IN NO EVENT SHALL BROADCOM CORPORATION BE LIABLE") is of the text.
    bsd = long_text("BSD-3-Clause")
    for words in ("THE COPYRIGHT HOLDERS AND CONTRIBUTORS", "THE COPYRIGHT HOLDER"):
        bsd = bsd.replace(words, "BROADCOM CORPORATION")
    lines = textwrap.wrap(" ".join(bsd.split()), width)
    body = "\n".join(f" * {line}" for line in lines)
    text = (
        f"/*\n * Copyright (c) 2010 Broadcom Corporation\n *\n{body}\n *\n"
        f" * {ALTERNATIVELY}\n */"
    )
    assert _answer(detector, text)[:1] == ["BSD-3-Clause OR GPL-2.0-only"]
    assert "variant not stated" in given.conditions()


@pytest.mark.parametrize(
    "after",
    [
        "Commercial licenses for this driver are available from Foo Inc.",
        "Foo Inc. maintains this driver for all of its users.",
        "The file vendor/bar.c is licensed under the Apache License 2.0.",
    ],
    ids=["commercial", "sentence", "part"],
)
def test_detect_words_between_a_text_and_its_alternative_give_none(
    detector: LicenseDetector, after: str
) -> None:
    text = f"Copyright (c) 2005 Foo Inc.\n\n{long_text('BSD-3-Clause')}\n\n{after}"
    assert not _answer(detector, f"{text}\n\n{ALTERNATIVELY}")


@pytest.mark.parametrize(
    "line",
    [
        "Copyright (c) 2005 Foo Inc., portions from libbar under the MPL",
        "Copyright (c) 2005 Foo Inc. (portions derived from libbar, under the ISC)",
        "Written by J Smith, derived from libbar under the GPL",
    ],
    ids=["portions", "derived", "written-by"],
)
def test_detect_a_byline_naming_a_part_gives_none(
    detector: LicenseDetector, line: str
) -> None:
    text = f"/*\n * {line}\n *\n{long_text('BSD-3-Clause')}\n\n{ALTERNATIVELY}\n */"
    assert not _answer(detector, text)


def test_detect_a_part_named_inside_the_text_gives_none(
    detector: LicenseDetector,
) -> None:
    bsd = long_text("BSD-3-Clause")
    cut = bsd.index("THIS SOFTWARE IS PROVIDED")
    inside = "This package includes code from libbar in its own subdirectory.\n\n"
    text = f"{bsd[:cut]}{inside}{bsd[cut:]}\n\n{ALTERNATIVELY}"
    assert not _answer(detector, text)


def test_a_holder_line_inside_a_text_fills_it() -> None:
    # A line of a holder's name inside the text shares no word of it, and
    # names no part: the text runs on.
    text = (
        "redistribution and use in source forms are permitted provided that "
        "the following conditions are met"
    )
    words = (
        "Redistribution and use in source forms are permitted\n"
        "ACME WIRELESS NETWORKS INTERNATIONAL HOLDINGS\n"
        "provided that the following conditions are met"
    )
    assert choicematch._fills(words, text)  # pylint: disable=protected-access
