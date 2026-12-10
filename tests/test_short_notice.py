# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A short input that is one GNU notice and nothing else answers its grant
(roadmap item 47): ``gplheaders.sole_grant`` reads it, and under ten words
only the notice answers (``noticegrants.short_notice``).

On the long-text fixtures' database (every licence of the List), so the
texts that hold such a sentence are there to win."""
# pylint: disable=missing-function-docstring

import pytest
from conftest import GivenWarnings
from long_text_db import long_text_detector

from licenseid.gplheaders import sole_grant
from licenseid.noticegrants import short_notice
from licenseid.types import CandidateMatch


@pytest.mark.parametrize(
    ("text", "answer"),
    [
        ("Licensed under the GNU Lesser General Public License v2.1", "LGPL-2.1-only"),
        ("GNU Affero General Public License (AGPL) version 3.0", "AGPL-3.0-only"),
        ("GNU Lesser General Public License, Version 3 (LGPLv3)", "LGPL-3.0-only"),
        ("GNU General Public License, either version 2.0 or later", "GPL-2.0-or-later"),
        ("GNU General Public License version 2 or newer", "GPL-2.0-or-later"),
        ("GNU General Public License v2 or later", "GPL-2.0-or-later"),
        ("GNU General Public License (GPLv2 or later)", "GPL-2.0-or-later"),
        ("GNU General Public License v2 (or later)", "GPL-2.0-or-later"),
        (
            "Released under the GNU Affero General Public License version 3 or later",
            "AGPL-3.0-or-later",
        ),
        (
            "This program is licensed under the GNU General Public License version 3",
            "GPL-3.0-only",
        ),
        # Something beside the notice: no grant.
        ("Not licensed under the GNU General Public License version 3", None),
        ("Compatible with the GNU General Public License version 3", None),
        ("GNU General Public License v2 with the Classpath exception", None),
        ("Licence: GNU General Public License version 2 or the Artistic License", None),
        ("GNU General Public License v2. Requires Python 3.8 or later", None),
        ("GNU General Public License v2 (GPLv3)", None),
        ("GNU General Public License v2 (LGPL)", None),
        ("GNU Lesser General Public License v3+", None),
        ("GNU General Public License v3 (+)", None),
        # "either version 2" alone: the long notice's grant, cut.
        ("GNU General Public License, either version 2", None),
        # A second name without a version is a second licence.
        ("GNU General Public License v3 and GNU Lesser General Public License", None),
        ("GNU Affero General Public License v3, GNU General Public License", None),
        # A joiner left after the grant phrases: another licence or grant.
        ("GNU General Public License v2 or any free software license", None),
        ("GNU General Public License v2 or any version", None),
        ("GNU General Public License v2 or the later version", None),
        ("GNU General Public License v2.0-or-later", None),
        # An "or later" before the name, which the grant does not read.
        ("GPLv3 or later (GNU General Public License v3)", None),
        ("Any later version of the GNU General Public License v2", None),
        ("GNU General Public License v3 and an option of your license", None),
        ("GNU General Public License v1", "GPL-1.0-only"),
        ("GNU Affero General Public License v1", None),
        # A word that lowers to a notice word only outside ASCII.
        ("This pac\u212aage: GNU General Public License v3", None),
        (
            "GNU General Public License v2 or GNU Lesser General Public License v2.1",
            None,
        ),
        ("GNU General Public License version 3 or greater", None),
        ("GNU General Public License version 3 and later", None),
        ("Copyright 2020 Foo. GNU General Public License version 3.", None),
        ("GNU General Public License", None),
        # No licence of that name and version: the Lesser GPL starts at 2.1.
        ("GNU Lesser General Public License v2.0 or later", None),
        ("GNU Library General Public License v2.1", None),
        ("GNU Library General Public License v2", "LGPL-2.0-only"),
        # A grant stated twice, one against the other.
        ("GNU General Public License v2.0 or later only", None),
    ],
)
def test_a_sole_notice_grants(text: str, answer: str | None) -> None:
    grant = sole_grant(text)
    assert (grant.license_id if grant else None) == answer


@pytest.mark.parametrize(
    "word",
    ["", "and", "any", "at", "later", "licence", "license", "option", "or", "your"],
)
def test_a_joiner_is_no_notice_word(word: str) -> None:
    grant = sole_grant(f"GNU General Public License v2, the {word} version")
    assert (grant.license_id if grant else None) == (None if word else "GPL-2.0-only")


def test_the_same_grant_twice_is_one() -> None:
    text = "GNU General Public License v2 (GNU General Public License v2)"
    assert sole_grant(text) is not None


def _candidate(license_id: str) -> CandidateMatch:
    return {"license_id": license_id}  # type: ignore[typeddict-item]


def test_only_the_notice_answers_under_ten_words() -> None:
    found = [_candidate("GPL-2.0-only")]
    assert short_notice(found, " ".join(["word"] * 9)) == {"GPL-2.0-only"}
    assert short_notice(found, " ".join(["word"] * 10)) == frozenset()


@pytest.mark.parametrize(
    ("text", "answer", "score"),
    [
        # Under ten words the text match found 3D-Slicer-1.0 at 0.9.
        ("Licensed under the GNU General Public License v2.0", "GPL-2.0-only", 0.836),
        (
            "Licensed under the GNU Lesser General Public License v2.1",
            "LGPL-2.1-only",
            0.836,
        ),
        # Was EPL-2.0 0.827 by text.
        (
            "GNU General Public License, either version 2.0 or later",
            "GPL-2.0-or-later",
            0.874,
        ),
    ],
)
def test_a_short_notice_answers(
    text: str, answer: str, score: float, given: GivenWarnings
) -> None:
    top = long_text_detector().detect(text=text)[0]
    assert (top["expression"], top["score"]) == (answer, score)
    # An "-only" under the bar is no printed answer: no warning (item 89).
    quiet = answer.endswith("-or-later") or score < 0.85
    assert given.conditions() == (set() if quiet else {"variant not stated"})


@pytest.mark.parametrize(
    "text",
    [
        "Not licensed under the GNU General Public License version 3",
        "GNU General Public License v2 with the Classpath exception",
        "Licence: GNU General Public License version 2 or the Artistic License",
    ],
)
def test_a_notice_with_more_answers_no_grant(text: str, given: GivenWarnings) -> None:
    found = long_text_detector().detect(text=text)
    assert all(r["score"] < 0.85 or "GPL" not in r["expression"] for r in found)
    given.take()
