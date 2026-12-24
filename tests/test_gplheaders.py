# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The pure reader of GNU notice headers (``licenseid.gplheaders``): each
grant's ID, the window that bounds it, the parts of a licence text that
speak of "or later" without granting it, and the font exception."""
# pylint: disable=missing-function-docstring

import json
import time
from pathlib import Path

import pytest
from timing import slack

from licenseid.gplheaders import has_font_exception, header_grants, unread_grants

GRANT = "under the terms of the GNU {} as published by the Free Software Foundation"
LATER = "; either version {} of the License, or (at your option) any later version."
ONLY = "; version {} of the License."


def _ids(text: str) -> list[str]:
    return [grant.license_id for grant in header_grants(text)]


@pytest.mark.parametrize(
    ("text", "ids"),
    [
        (GRANT.format("General Public License") + ONLY.format("2"), ["GPL-2.0-only"]),
        (
            GRANT.format("General Public License") + LATER.format("3"),
            ["GPL-3.0-or-later"],
        ),
        (
            GRANT.format("Lesser General Public License") + ONLY.format("2.1"),
            ["LGPL-2.1-only"],
        ),
        (
            GRANT.format("Library General Public License") + ONLY.format("2"),
            ["LGPL-2.0-only"],
        ),
        (
            GRANT.format("Affero General Public License") + LATER.format("3"),
            ["AGPL-3.0-or-later"],
        ),
        (GRANT.format("General Public License") + ".", []),  # no version
        # Each grant reads its own window: the second's "later" is not the first's.
        (
            GRANT.format("General Public License")
            + ONLY.format("2")
            + " "
            + GRANT.format("Lesser General Public License")
            + LATER.format("3"),
            ["GPL-2.0-only", "LGPL-3.0-or-later"],
        ),
    ],
    ids=["only", "later", "lesser", "library", "affero", "no-version", "two"],
)
def test_each_grant_names_its_id(text: str, ids: list[str]) -> None:
    assert _ids(text) == ids


@pytest.mark.parametrize(
    ("text", "ids"),
    [
        (
            (
                " * under the terms of the GNU General Public\n"
                " * License v2 as published by the Free Software Foundation."
            ),
            ["GPL-2.0-only"],
        ),
        (
            (
                "# under the terms of the GNU Lesser General Public\n"
                "# License as published by the Free Software Foundation; either\n"
                "# version 2.1 of the License, or (at your option) any later version."
            ),
            ["LGPL-2.1-or-later"],
        ),
        (
            (
                " * under the terms of the GNU General Public License\n"
                " * as published by the Free Software Foundation; either version\n"
                " * 2 of the License, or (at your option) any later version."
            ),
            ["GPL-2.0-or-later"],
        ),
    ],
    ids=["license-v2", "lesser", "either-version"],
)
def test_a_notice_wrapped_in_comment_marks(text: str, ids: list[str]) -> None:
    assert _ids(text) == ids


@pytest.mark.parametrize(
    ("text", "ids"),
    [
        ("the GNU General Public License (GPLv2).", ["GPL-2.0-only"]),
        ("the GNU General Public License, rev 3 of the build.", []),
    ],
    ids=["gplv2", "rev"],
)
def test_a_v_starts_a_word_or_follows_gpl(text: str, ids: list[str]) -> None:
    assert _ids(text) == ids


def test_the_gap_does_not_backtrack() -> None:
    # A run of marks after "GNU" and "version" that never ends in a word.
    text = ("GNU" + " *" * 20_000 + " version" + " #" * 20_000) * 2
    start = time.monotonic()
    assert not _ids(text)
    assert time.monotonic() - start < slack(1.0)


def test_a_grant_past_the_window_is_not_read() -> None:
    far = GRANT.format("General Public License") + " x" * 600 + ONLY.format("2")
    assert not _ids(far)


@pytest.mark.parametrize(
    "before",
    [
        # The appendix's sample notice: placeholder, then copyright.
        (
            "How to Apply These Terms to Your New Programs\n"
            "<one line to give the program's name and a brief idea>\n"
            "Copyright (C) <year> <name of author>\n"
        ),
        # The licence's own explanation of "any later version" (GPL-2.0 s. 9).
        (
            "specifies a version number of this License which applies to it and"
            ' "any later version"\n'
        ),
    ],
    ids=["sample-notice", "terms"],
)
def test_or_later_in_the_licence_text_is_no_grant(before: str) -> None:
    text = before + GRANT.format("General Public License") + LATER.format("2")
    assert _ids(text) == ["GPL-2.0-only"]


def test_the_font_exception() -> None:
    assert has_font_exception(
        "As a special exception, if you create a document "
        "which uses this font, and embed this font"
    )
    assert not has_font_exception("As a special exception, you may link it.")


@pytest.mark.parametrize(
    ("after", "doubted"),
    [
        ("This project is dual-licensed.", True),
        ("It is dually licensed.", True),
        ("This project is not dual-licensed.", False),
        ("This project isn't dual-licensed.", False),
        ("It is never dual licensed.", False),
        ("Not dual-licensed, but one notice is dual licensed.", True),
    ],
    ids=["dual", "dually", "not", "isnt", "never", "one-of-two"],
)
def test_a_denied_dual_licence_doubts_no_grant(after: str, doubted: bool) -> None:
    text = GRANT.format("General Public License") + LATER.format("3") + " " + after
    assert [grant.doubted for grant in header_grants(text)] == [doubted]


@pytest.mark.parametrize(
    ("after", "ids"),
    [
        (" or greater.", {"GPL-3.0-only", "GPL-3.0-or-later"}),
        (" or higher.", {"GPL-3.0-only", "GPL-3.0-or-later"}),
        (", and later.", {"GPL-3.0-only", "GPL-3.0-or-later"}),
        ("+.", set()),
        (" or later.", set()),
        (".", set()),
        (". Python 3.8 or higher is needed.", set()),
        (" of the License or greater.", {"GPL-3.0-only", "GPL-3.0-or-later"}),
        (
            " of the License, or any version greater.",
            {"GPL-3.0-only", "GPL-3.0-or-later"},
        ),
        (
            ", or (at your option) any higher version.",
            {"GPL-3.0-only", "GPL-3.0-or-later"},
        ),
        (" of the License, or (at your option) any later version.", set()),
    ],
    ids=[
        "greater",
        "higher",
        "and-later",
        "plus",
        "later",
        "plain",
        "elsewhere",
        "of-the-license",
        "any-version",
        "option-any",
        "any-later",
    ],
)
def test_words_that_grant_more_than_a_version(after: str, ids: set[str]) -> None:
    text = GRANT.format("General Public License") + ", version 3" + after
    assert unread_grants("You can redistribute it and/or modify it " + text) == ids
    assert not unread_grants(f"Tools {text}")  # no grant sentence


@pytest.mark.parametrize(
    "after",
    [" of the License, or any version greater.", " of the License, or later."],
)
def test_either_with_words_no_reader_reads(after: str) -> None:
    """ "either version 3" reads "or later" here, but no phrase every reader
    reads grants it: neither ID is sure (both are the base, never
    "-or-later-only")."""
    text = GRANT.format("General Public License") + ", either version 3" + after
    assert unread_grants("You can redistribute it and/or modify it " + text) == {
        "GPL-3.0-only",
        "GPL-3.0-or-later",
    }


@pytest.mark.parametrize(
    "license_id",
    ["GPL-3.0-only", "AGPL-3.0-only", "LGPL-2.1-only", "GPL-2.0-only"],
)
def test_a_full_text_and_its_own_appendix_grant_nothing_unread(
    license_id: str,
) -> None:
    """The appendix of a GNU text ("either version 3 of the License, or (at
    your option) any later version") is read "or later" by the phrase every
    reader reads: no grant of it is unread."""
    path = Path(__file__).parent / "fixtures/license-text-long" / f"{license_id}.json"
    text = json.loads(path.read_text("utf-8"))["license_text"]
    assert unread_grants(text) == frozenset()
