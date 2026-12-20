# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A name hit joined to a GNU licence is one half of a choice or a list
(``namegnu.joins_a_gnu_licence``, roadmap item 88): no answer. Made-up rows,
as in ``test_namehits``; the notice reader's half is in
``test_grant_sentence``."""
# pylint: disable=missing-function-docstring,redefined-outer-name

import time
from collections.abc import Generator

import pytest
from matcher_db import Lic, seeded_db
from timing import slack

from licenseid.database import LicenseDatabase
from licenseid.namegnu import _fold, joins_a_gnu_licence
from licenseid.normalize import normalize_text
from licenseid.shorttext import match_name_tier

ROWS = [
    Lic("Glue-1.0", "Glue Name"),
    Lic("Moz-1.1", "Moz Public License 1.1"),
    Lic("GPL-9.0-only", "Zed General Public License v9.0 only"),
    Lic("GPL-9.0-or-later", "Zed General Public License v9.0 or later"),
    Lic("LGPL-9.0-only", "Zed Lesser General Public License v9.0 only"),
]


@pytest.fixture(scope="module")
def db() -> Generator[LicenseDatabase, None, None]:
    for path in seeded_db("test_name_gnu_join", ROWS):
        yield LicenseDatabase(path)


def hits(db: LicenseDatabase, text: str) -> list[str]:
    """The IDs of the hits above 1 that stand for *text*."""
    found = match_name_tier(db, normalize_text(text), text).found
    return [m["license_id"] for m in found if m["score"] > 1.0]


@pytest.mark.parametrize(
    ("text", "stands"),
    [
        # A GNU short name or a GNU name joined to the hit: one half.
        ("Used under the GPL version 2 or the Glue Name, at your option", []),
        ("Used under the Glue Name or GNU General Public License version 2", []),
        ("Used under the Glue Name and the GPLv2", []),
        ("Used under LGPL-2.1 / Glue Name", []),
        ("Glue Name & AGPL", []),
        ("LGPL version 2.1 or the Moz Public License version 1.1", []),
        # An "or later" grant joins nothing; the second "or" still does.
        ("Used under the GPL version 2 or later, or the Glue Name", []),
        # Not joined: another sentence, a comma, a tool of GNU.
        ("Used under the Glue Name. Built with the GPL tools", ["Glue-1.0"]),
        ("Used under the Glue Name; GPL code lives elsewhere", ["Glue-1.0"]),
        ("Used under the Glue Name, unlike GPL code", ["Glue-1.0"]),
        ("Used under the Glue Name and built with GNU make", ["Glue-1.0"]),
        ("Used under the Glue Name and runs on GNU/Linux", ["Glue-1.0"]),
        # "Public" is no word of the hit's own: a GNU name holds it.
        ("Moz Public License 1.1, see the GNU General Public notes", ["Moz-1.1"]),
        # A GNU hit and a second GNU licence joined to it.
        (
            (
                "Zed Lesser General Public License v9.0 only or GNU General Public "
                "License v2"
            ),
            [],
        ),
        ("Zed General Public License v9.0 or later, or the LGPL", []),
        # A GNU hit alone, its own short name beside it, its grant.
        ("Used under the Zed General Public License v9.0 only", ["GPL-9.0-only"]),
        ("Zed General Public License v9.0 only (GPL)", ["GPL-9.0-only"]),
        ("Zed General Public License v9.0 or later", ["GPL-9.0-or-later"]),
    ],
)
def test_a_name_joined_to_a_gnu_licence(
    db: LicenseDatabase, text: str, stands: list[str]
) -> None:
    assert hits(db, text) == stands


@pytest.mark.parametrize(
    ("raw", "license_id", "joined"),
    [
        ("MIT License or GPL", "MIT", True),
        ("GPL or MIT License", "MIT", True),
        ("MIT License or GPL-3.0-or-later", "MIT", True),
        ("MIT License or GPLv2+", "MIT", True),
        ("MIT License OR gnu lesser terms", "MIT", True),
        ("MIT License or GPL-compatible terms", "MIT", False),
        ("MIT License or GNU", "MIT", False),
        ("MIT License", "MIT", False),
        ("GPL", "MIT", False),
        ("GPL or LGPL", "GPL-2.0-only", True),
        ("GPL v2 or later", "GPL-2.0-or-later", False),
        ("GNU GPL v2\n\nor the MIT License", "MIT", False),
        ("MIT License, alternatively GPL", "MIT", True),
        ("GNU General Public License version 2 or the MIT License", "MIT", True),
        # A join that touches one name alone joins it to nothing.
        ("MIT License and is GPL compatible", "MIT", False),
        ("MIT License and tested on GPL systems", "MIT", False),
        ("MIT License, built with GNU make and GPL tools", "MIT", False),
        ("MIT License for the code and docs, no GPL", "MIT", False),
        ("MIT License / not GPL", "MIT", False),
        ("GNU Free Software Foundation and MIT License", "MIT", False),
        ("MIT License, compatible with GPL and LGPL", "MIT", False),
        ("GNU Library or Lesser General Public License", "LGPL-2.0-only", False),
        # ";" ends a sentence but before a join; "GNU" before a word of no
        # licence names none.
        ("MIT License; or GPL", "MIT", True),
        ("MIT License or GNU make", "MIT", False),
        # "GPL compatible" says what the input works with.
        ("MIT License and GPLv3 compatible", "MIT", False),
        ("MIT License & GPL incompatible", "MIT", False),
        # A version, or "GNU" heading the short name, before "compatible".
        ("MIT License and GPL v3 compatible", "MIT", False),
        ("MIT License and GNU GPL compatible", "MIT", False),
        ("Apache License 2.0, and GNU GPL v3 compatible", "Apache-2.0", False),
        ("MIT License or GNU GPL", "MIT", True),
        ("MIT License or GPL v3", "MIT", True),
        # A dash, "and/or", "under the terms of", ";" before a join.
        ("GPL version 2 \u2013 or the MIT License", "MIT", True),
        ("GPL version 2 and/or the MIT License", "MIT", True),
        ("GPL v2, alternatively under the terms of the MIT License", "MIT", True),
        ("GPL version 2; or, at your option, the MIT License", "MIT", True),
        ("GPL version 2; MIT License elsewhere", "MIT", False),
        ("GPL version 2. MIT License elsewhere", "MIT", False),
        # Only an article after "and": the wording of a choice lists nothing.
        ("GPL and the MIT License", "MIT", True),
        ("MIT License and terms of the GPL apply", "MIT", False),
        ("MIT License and under GPL", "MIT", True),
        ("MIT License and under the terms of the GPL.", "MIT", True),
        ("MIT License & under the GPL", "MIT", True),
        ("MIT License / under GPL", "MIT", True),
        ("MIT License or, if you prefer, the GPL.", "MIT", True),
        ("MIT License or, at your discretion, the GPL.", "MIT", True),
        ("MIT License or, if you wish, the GPL.", "MIT", True),
        ("MIT License or under GPL", "MIT", True),
        # The wording of a choice with no joining word joins too (item 91).
        ("MIT License, at your option GPL version 2", "MIT", True),
        ("GPL version 2, at your choice the MIT License", "MIT", True),
        ("MIT License, at your discretion under the GPL", "MIT", True),
        ("MIT License, if you prefer the LGPL v2.1", "MIT", True),
        ("MIT License, at the user's option GPL version 2", "MIT", True),
        ("MIT License, at the licensee's own choice the GPL", "MIT", True),
        ("MIT License, at their option GPL", "MIT", True),
        ("MIT License, at the user\u2019s option GPL version 2", "MIT", True),
        ("MIT License, if you like the GPL tools, see contrib", "MIT", False),
        ("MIT License or, at the user's option, the GPL", "MIT", True),
        # "Optionally" and "if you wish" list a part, not a licence.
        ("MIT License, optionally GPL plugins are supported", "MIT", False),
        ("MIT License, if you wish GPL extras can be enabled", "MIT", False),
        ("MIT License or, at your own option, the GPL", "MIT", True),
        ("MIT License, at the GPL option", "MIT", False),
        ("MIT License, at any option GPL", "MIT", False),
        ("MIT License, unlike your choice GPL", "MIT", False),
        ("MIT License, at your own risk the GPL", "MIT", False),
        ("MIT License at your option. GPL code lives elsewhere", "MIT", False),
        ("MIT License, at your own risk; GPL tools", "MIT", False),
    ],
)
def test_the_rule_alone(raw: str, license_id: str, joined: bool) -> None:
    assert joins_a_gnu_licence(raw, license_id, frozenset({"mit", "license"})) is (
        joined
    )


def test_the_rule_is_linear() -> None:
    raw = "MIT GPL " * 5_000 + "x"
    start = time.monotonic()
    joins_a_gnu_licence(raw, "MIT", frozenset({"mit"}))
    assert time.monotonic() - start < slack(0.5)


def test_words_other_names_share_are_no_mention_of_the_hit() -> None:
    # "Public" is in a GNU name; "GNU" of a hit that is no GNU licence is
    # no word of its own.
    assert not joins_a_gnu_licence(
        "GPL or Public Domain", "Moz-1.1", frozenset({"moz", "public", "license"})
    )
    assert not joins_a_gnu_licence(
        "GNU GPL or GNU tools", "Glue-1.0", frozenset({"gnu", "glue"})
    )


def test_keywords_fold_in_ascii_case_only() -> None:
    # The Kelvin sign is no "k" (AGENTS.md: keywords match in ASCII case).
    assert _fold("GNU Or \u212a") == "gnu or \u212a"
