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

import json
import time
from collections.abc import Generator
from pathlib import Path

import pytest
from conftest import GivenWarnings, make_memory_db_path
from long_text_db import long_text_detector
from resolver_corpus import corpus_db_path
from timing import slack

from licenseid.detector import LicenseDetector
from licenseid.gplheaders import _RE_UNREAD_GRANT, header_grants

# The font exception of the GPL, as a notice states it.
FONT = (
    "As a special exception, if you create a document which uses this font, "
    "and embed this font or unaltered portions of this font into the "
    "document, this font does not by itself cause the resulting document to "
    "be covered by the GNU General Public License."
)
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


@pytest.mark.parametrize(
    "words",
    [
        " or greater",
        " or higher",
        " or above",
        " and later",
        " of the License or greater",
        " of the License, or any version greater",
        " of the License, or (at your option) any greater version",
    ],
)
def test_a_version_with_words_no_reader_reads_answers_no_variant(
    words: str,
) -> None:
    text = GPL3.replace("version 3.", f"version 3{words}.")
    assert long_text_detector().detect(text=text) == []


@pytest.mark.parametrize(
    ("name", "version", "license_id"),
    [
        ("General Public License", "3", "GPL-3.0-only"),
        ("Lesser General Public License", "2.1", "LGPL-2.1-only"),
        ("Lesser General Public License", "3", "LGPL-3.0-only"),
        ("Affero General Public License", "3", "AGPL-3.0-only"),
    ],
    ids=["gpl-3", "lgpl-2.1", "lgpl-3", "agpl-3"],
)
def test_words_no_reader_reads_above_a_text_leave_no_answer(
    name: str, version: str, license_id: str, given: GivenWarnings
) -> None:
    path = Path(__file__).parent / "fixtures" / "license-text-long"
    text = json.loads((path / f"{license_id}.json").read_text("utf-8"))["license_text"]
    grant = f"Licensed under the GNU {name} version {version} or greater.\n\n"
    assert long_text_detector().detect(text=text)[0]["expression"] == license_id
    assert not long_text_detector().detect(text=grant + text)
    assert given.conditions() <= {"variant not stated"}


@pytest.fixture(name="listed", scope="module")
def _listed() -> Generator[LicenseDetector, None, None]:
    """Every licence of the List, the deprecated bare IDs too."""
    for path in corpus_db_path("notice_only", make_memory_db_path):
        yield LicenseDetector(path)


def test_an_only_notice_as_written_answers_the_bare_id(
    listed: LicenseDetector, given: GivenWarnings
) -> None:
    # The notice says no more than "version 3": its bare ID, with the text
    # and similarity of its "-only" twin (the bare row has no text).
    detector = listed
    auto = detector.detect(text=GPL3)[0]
    given.take()
    top = detector.detect(text=GPL3, variant="as-written")[0]
    assert top["expression"] == "GPL-3.0" and top["score"] == auto["score"]
    assert top["similarity"] == auto["similarity"] and top["similarity"]
    assert not given.conditions()
    later = GPL3.replace(
        _V3, "Foundation, either version 3 of the License, or any later version."
    )
    assert detector.detect(text=later, variant="as-written")[0]["expression"] == (
        "GPL-3.0-or-later"
    )
    # A short notice has no twin beside it: the bare ID reads its twin's text.
    short = detector.detect(
        text="Licensed under the GNU General Public License v3", variant="as-written"
    )[0]
    assert short["expression"] == "GPL-3.0" and short["similarity"]
    # The font exception keeps the licence as written too.
    font = detector.detect(text=f"{GPL3}\n\n{FONT}", variant="as-written")[0]
    assert font["expression"] == "GPL-3.0 WITH Font-exception-2.0"


@pytest.mark.parametrize(
    "text",
    [
        (
            "Q: Can I use FooLib in a project that is distributed under the GNU "
            "General Public License version 3?\nA: Yes. FooLib is permissively "
            "licensed, so it can be combined with code under the GNU General Public "
            "License version 3 without any problem."
        ),
        (
            "Copyright 2024 Example Corp. This file is NOT licensed under the GNU "
            "General Public License. It was tested with Python version 3 on Linux "
            "and macOS and needs no other packages to run."
        ),
        (
            "Version 4 of this tool drops the bundled copy of readline, which was "
            "distributed under the GNU General Public License version 3. Users who "
            "need line editing should install it separately."
        ),
    ],
    ids=["faq", "negation", "migration"],
)
def test_prose_near_a_gnu_name_gives_no_answer(text: str, given: GivenWarnings) -> None:
    found = long_text_detector().detect(text=text)
    assert not [r for r in found if r["score"] >= 0.85]
    given.take()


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
    ],
    ids=["greater", "above", "and-later", "higher", "plus", "dual"],
)
def test_a_doubted_only_notice_gives_no_answer(text: str, given: GivenWarnings) -> None:
    assert [g.doubted for g in header_grants(text)] == [True]
    found = long_text_detector().detect(text=text)
    assert not [r for r in found if r["score"] >= 0.85]
    given.take()


#: A README's first paragraph, so that the input is read as a text.
README = (
    "A small viewer for foo files, written in Python. It reads the files of a "
    "folder, draws each one on the screen and keeps the last place you looked "
    "at, so that you can come back to it later.\n\n"
)


@pytest.mark.parametrize(
    "text",
    [
        GPL3.replace(_V3, "Foundation, version 3, or the Mozilla Public License."),
        # cairo's header, and the GPL's notice with a second licence: the text
        # tier would read the notice's own words.
        (
            " * This library is free software; you can redistribute it and/or\n"
            " * modify it either under the terms of the GNU Lesser General Public\n"
            " * License version 2.1 as published by the Free Software Foundation\n"
            ' * (the "LGPL") or, at your option, under the terms of the Mozilla\n'
            ' * Public License Version 1.1 (the "MPL").'
        ),
        GPL3.replace(
            _V3,
            "Foundation, version 3 as published by the Free Software "
            "Foundation, or the MIT License.",
        ),
        GPL3.replace(
            _V3, "Foundation, version 3 or the GNU General Public License version 2."
        ),
        README + "This program is licensed under the GNU General Public License "
        "version 3 or later, or the MIT License, at your option.",
        README + "This program is licensed under the GNU General Public License "
        "v3.0 or later, or commercial licence terms from Foo Ltd.",
        # CKEditor's: no grant sentence, but "a dual-license model".
        README + "Licensed under a dual-license model, this software is "
        "available under:\n\n* the GNU General Public License Version 2 or "
        "later,\n* or commercial license terms from Foo Ltd.",
    ],
    ids=["only", "cairo", "or-mit", "or-gpl2", "or-later", "commercial", "dual"],
)
def test_one_half_of_a_choice_gives_no_answer(text: str, given: GivenWarnings) -> None:
    # Roadmap item 88: the notice grants a choice of two licences.
    found = long_text_detector().detect(text=text)
    assert not [r for r in found if r["score"] >= 0.85]
    given.take()


def test_the_unread_grant_regex_does_not_backtrack() -> None:
    text = "x" + " " * 50_000
    start = time.monotonic()
    for at in range(0, len(text), 1_000):
        _RE_UNREAD_GRANT.match(text, at)
    assert time.monotonic() - start < slack(1)
