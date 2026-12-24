# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Edges of the marker readers on the whole List: a GPL name written with a
version, a mention wrapped over two lines, a heading, a blank first line."""
# pylint: disable=missing-function-docstring,protected-access

import pytest

from licenseid.database import LicenseDatabase
from licenseid.mentions import (
    _name_variants,
    in_sentences,
    on_first_line,
    under_headings,
)
from licenseid.types import LicenseDetails


def _ids(found: list[LicenseDetails]) -> list[str]:
    return [c["license_id"] for c in found]


@pytest.mark.parametrize(
    ("name", "variant"),
    [
        ("GPL License version 3 or any version later", "GPL-3.0-or-later"),
        ("LGPL v2.1", "LGPL-2.1-only"),
        ("AGPL version 3.0 or newer", "AGPL-3.0-or-later"),
    ],
)
def test_a_gpl_name_with_a_version_is_tried_as_its_id(name: str, variant: str) -> None:
    assert _name_variants(name)[-1] == variant


def test_a_mention_of_a_gpl_name_answers_its_id(corpus_db: LicenseDatabase) -> None:
    text = "This library is licensed under the GPL License version 3 or any later."
    assert _ids(in_sentences(corpus_db, text)) == ["GPL-3.0-or-later"]


def test_a_mention_wrapped_under_a_heading_is_read_whole(
    corpus_db: LicenseDatabase,
) -> None:
    text = "## License\nThis project is licensed\nunder the MIT License.\n"
    assert _ids(under_headings(corpus_db, text)) == ["MIT"]


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("# License\nMIT License\n", ["MIT"]),
        ("Licensing\nMIT License\n", ["MIT"]),
        ("License\n=======\nMIT License\n", ["MIT"]),
        ("License\r\n=======\r\nMIT License\r\n", ["MIT"]),
        ("=======\n  License terms\n=======\nMIT License\n", ["MIT"]),
        ("=======\nThe License\n=======\nMIT License\n", []),
        ("License:\n=======\nMIT License\n", []),
    ],
    ids=["markdown", "line", "underline", "crlf", "box", "words-before", "colon"],
)
def test_a_heading_is_a_line_of_license_and_words(
    corpus_db: LicenseDatabase, text: str, found: list[str]
) -> None:
    """An underline or a box around it changes nothing."""
    assert _ids(under_headings(corpus_db, text)) == found


def test_a_text_of_blank_lines_has_no_first_line(corpus_db: LicenseDatabase) -> None:
    assert not on_first_line(corpus_db, "\n  \n\t\n")
