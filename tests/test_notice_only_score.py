# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A GNU notice without "or later" clears the answer bar (roadmap item 73):
its candidate scores 0.90, floored to 0.855 against the text match; at 0.88
each of these scored 0.836 to 0.841 and gave no answer.

On the long-text fixtures' database (every licence of the List), so the
"or later" texts and the other GNU versions are there to win."""
# pylint: disable=missing-function-docstring

import time

import pytest
from conftest import GivenWarnings
from long_text_db import long_text_detector
from timing import slack

from licenseid.gplheaders import _RE_CHOICE, _RE_UNREAD_GRANT, header_grants

# The List's GPL-3.0-only header.
GPL3 = """Copyright (C) <year> <name of author>
This program is free software: you can redistribute it and/or modify it under \
the terms of the GNU General Public License as published by the Free Software \
Foundation, version 3.

This program is distributed in the hope that it will be useful, but WITHOUT ANY \
WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A \
PARTICULAR PURPOSE. See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License along with \
this program. If not, see <https://www.gnu.org/licenses/>."""
# Linux's include/linux/edd.h, its description cut.
KERNEL = """/*
 * linux/include/linux/edd.h
 *  Copyright (C) 2002, 2003, 2004 Dell Inc.
 *  by Matt Domsch <Matt_Domsch@dell.com>
 *
 * structures and definitions for the int 13h, ax={41,48}h
 * BIOS Enhanced Disk Drive Services
 * This is based on the T13 group document D1572 Revision 0 (August 14 2002)
 * available at http://www.t13.org/docs2002/d1572r0.pdf.  It is
 * very similar to D1484 Revision 3 http://www.t13.org/docs2002/d1484r3.pdf
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License v2.0 as published by
 * the Free Software Foundation
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 */"""
LGPL_V3 = """This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Lesser General Public License V3 as published by
the Free Software Foundation.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU Lesser General Public License for more details.

You should have received a copy of the GNU Lesser General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>."""
# Debian's copyright file of cairo; the second, a cairo header (cairo.h).
CAIRO = """Every source file in the implementation of cairo is available to be
redistributed and/or modified under the terms of either the GNU Lesser
General Public License (LGPL) version 2.1 or the Mozilla Public
License (MPL) version 1.1."""
CAIRO_H = """ * This library is free software; you can redistribute it and/or
 * modify it either under the terms of the GNU Lesser General Public
 * License version 2.1 as published by the Free Software Foundation
 * (the "LGPL") or, at your option, under the terms of the Mozilla
 * Public License Version 1.1 (the "MPL")."""
_MPL = "or the Mozilla Public\nLicense (MPL) version 1.1."


@pytest.mark.parametrize(
    ("text", "answer"),
    [
        (GPL3, "GPL-3.0-only"),
        (GPL3.replace("General", "Affero General"), "AGPL-3.0-only"),
        (KERNEL, "GPL-2.0-only"),
        (LGPL_V3, "LGPL-3.0-only"),
    ],
    ids=["gpl-3", "agpl-3", "kernel", "lgpl-v3"],
)
def test_an_only_notice_answers(text: str, answer: str, given: GivenWarnings) -> None:
    top = long_text_detector().detect(text=text)[0]
    assert (top["expression"], top["score"]) == (answer, 0.855)
    assert given.conditions() == {"variant not stated"}


def test_an_or_later_grant_where_a_choice_stands_answers(given: GivenWarnings) -> None:
    text = CAIRO.replace(_MPL, "or (at your option) any later version.")
    top = long_text_detector().detect(text=text)[0]
    assert (top["expression"], top["score"]) == ("LGPL-2.1-or-later", 0.874)
    assert not given.conditions()


_V3 = "Foundation, version 3."


@pytest.mark.parametrize(
    "text",
    [
        GPL3.replace(_V3, "Foundation, version 3 or greater."),
        GPL3.replace(_V3, "Foundation, version 3, or above."),
        GPL3.replace(_V3, "Foundation, version 3 and later."),
        GPL3.replace(_V3, "Foundation, version 3 or higher."),
        GPL3.replace(_V3, "Foundation, version 3+."),
        GPL3.replace(
            "This program is", "This file is dual licensed under the MIT"
        ).replace("modify it under", "license and, or modify it under"),
        CAIRO,
        GPL3.replace(_V3, "Foundation, version 3, or the MIT license."),
    ],
    ids=["greater", "above", "and-later", "higher", "plus", "dual", "cairo"]
    + ["or-mit"],
)
def test_a_doubted_only_notice_gives_no_answer(text: str, given: GivenWarnings) -> None:
    assert [g.doubted for g in header_grants(text)] == [True]
    found = long_text_detector().detect(text=text)
    assert not [r for r in found if r["score"] >= 0.85]
    given.take()


def test_the_unread_grant_regex_does_not_backtrack() -> None:
    text = "x" + " " * 50_000
    start = time.monotonic()
    for at in range(0, len(text), 1_000):
        _RE_UNREAD_GRANT.match(text, at)
    assert time.monotonic() - start < slack(1)


@pytest.mark.parametrize(
    ("text", "grants"),
    [
        (CAIRO_H, [("LGPL-2.1-only", True)]),
        (
            CAIRO.replace(_MPL, "or the GNU Free Documentation License 1.3."),
            [("LGPL-2.1-only", True)],
        ),
        (
            CAIRO.replace(
                _MPL, "or a Creative Commons Attribution 4.0 International License."
            ),
            [("LGPL-2.1-only", True)],
        ),
        (
            CAIRO.replace(_MPL, "or the GNU General Public License version 2."),
            [("LGPL-2.1-only", False), ("GPL-2.0-only", False)],
        ),
        (
            CAIRO.replace(_MPL, "or the LGPL version 3 license."),
            [("LGPL-2.1-only", False)],
        ),
        (
            CAIRO.replace(_MPL, "or (at your option) Version 3 of this License."),
            [("LGPL-2.1-only", False)],
        ),
        (
            CAIRO.replace(_MPL, "or any part of this license."),
            [("LGPL-2.1-only", False)],
        ),
        (
            CAIRO.replace(_MPL, ". Other files are under the MIT License."),
            [("LGPL-2.1-only", False)],
        ),
        (
            CAIRO.replace(_MPL, "or, at your option, any later version."),
            [("LGPL-2.1-or-later", False)],
        ),
    ],
    ids=[
        "cairo-h",
        "gfdl",
        "cc-by",
        "gnu-choice",
        "short-name",
        "same-licence",
        "lower-case",
        "after-sentence",
        "or-later",
    ],
)
def test_another_licence_after_the_version(
    text: str, grants: list[tuple[str, bool]]
) -> None:
    assert [(g.license_id, g.doubted) for g in header_grants(text)] == grants


def test_the_choice_regex_does_not_backtrack() -> None:
    text = "x" + " " * 50_000 + " or the" + " " * 50_000
    start = time.monotonic()
    for at in range(0, len(text), 1_000):
        _RE_CHOICE.match(text, at)
    assert time.monotonic() - start < slack(1)
