# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The pure reader of GNU notice headers (``licenseid.gplheaders``): each
grant's ID, the window that bounds it, the parts of a licence text that
speak of "or later" without granting it, and the font exception."""
# pylint: disable=missing-function-docstring

import pytest

from licenseid.gplheaders import has_font_exception, header_grants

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
