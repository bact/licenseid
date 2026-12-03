# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A GNU notice's grant holds back a text match of another GNU licence
(``licenseid.noticegrants``, roadmap item 86).

The detect() rows run on the long-text fixtures' database (every licence of
the List): GPL-1.0's own notice, LGPL and AGPL texts are there to win."""
# pylint: disable=missing-function-docstring

from typing import cast

import pytest
from conftest import GivenWarnings
from long_text_db import long_text_detector

from licenseid.noticegrants import held_to_notice
from licenseid.types import InternalMatch

# A Linux kernel notice: its last paragraph is word for word GPL-1.0's.
LATER_675 = """/*
 *  This program is free software; you can redistribute it and/or modify
 *  it under the terms of the GNU General Public License as published by
 *  the Free Software Foundation; either version 2 of the License, or
 *  (at your option) any later version.
 *
 *  This program is distributed in the hope that it will be useful,
 *  but WITHOUT ANY WARRANTY; without even the implied warranty of
 *  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 *  GNU General Public License for more details.
 *
 *  You should have received a copy of the GNU General Public License
 *  along with this program; if not, write to the Free Software
 *  Foundation, Inc., 675 Mass Ave, Cambridge, MA 02139, USA.
 */"""
ONLY_2 = """/*
 * This program is free software; you can redistribute it and/or modify it
 * under the terms of the GNU General Public License version 2 as published by
 * the Free Software Foundation.
 *
 * This program is distributed in the hope that it will be useful, but WITHOUT
 * ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or
 * FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public License for
 * more details.
 *
 * You should have received a copy of the GNU General Public License along with
 * this program.  If not, see <http://www.gnu.org/licenses/>.
 */"""
STATED = "variant not stated"
GRANT_2 = "the GNU General Public License; either version 2 of the License."


def _matches(*ids: str, exact: str = "") -> list[InternalMatch]:
    return [cast(InternalMatch, {"license_id": i, "exact": i == exact}) for i in ids]


def _ids(matches: list[InternalMatch]) -> list[str]:
    return [m["license_id"] for m in matches]


@pytest.mark.parametrize(
    ("text", "is_pure", "kept"),
    [
        (GRANT_2, False, ["GPL-2.0-or-later", "GPL-2.0-only", "GPL-2.0+", "MIT"]),
        (GRANT_2, True, None),  # a licence text names other versions
        ("No notice here.", False, None),
    ],
    ids=["grant", "pure", "no-grant"],
)
def test_other_gnu_licences_are_held_back(
    text: str, is_pure: bool, kept: list[str] | None
) -> None:
    ranked = _matches(
        "GPL-1.0-only",
        "GPL-2.0-or-later",
        "LGPL-2.0-or-later",
        "GPL-2.0-only",
        "AGPL-3.0-only",
        "GPL-2.0+",
        "MIT",
    )
    assert _ids(held_to_notice(ranked, text, is_pure)) == (kept or _ids(ranked))


@pytest.mark.parametrize(
    ("text", "answer"),
    [(LATER_675, "GPL-2.0-or-later"), (ONLY_2, "GPL-2.0-only")],
    ids=["675-mass-ave", "version-2"],
)
def test_the_notice_answers_its_own_version(
    text: str, answer: str, given: GivenWarnings
) -> None:
    top = long_text_detector().detect(text=text)
    assert (top[0]["expression"], top[0]["score"] >= 0.85) == (answer, True)
    assert given.conditions() == (set() if "later" in answer else {STATED})


@pytest.mark.parametrize(
    ("text", "ranked", "kept"),
    [
        # AGPL-1.0 is Affero's, not GNU's: its "GPL version 3" grants no veto.
        (
            "the GNU General Public License version 3",
            ("AGPL-1.0-only", "GPL-3.0-only"),
            ["AGPL-1.0-only", "GPL-3.0-only"],
        ),
        # The appendix's "Gnomovision version 69" is no version of the GPL.
        (
            "the GNU General Public License for more details. Gnomovision version 69",
            ("GPL-2.0-only",),
            ["GPL-2.0-only"],
        ),
    ],
    ids=["agpl-1.0", "no-fsf-version"],
)
def test_only_fsf_versions_count(
    text: str, ranked: tuple[str, ...], kept: list[str]
) -> None:
    assert _ids(held_to_notice(_matches(*ranked), text, False)) == kept


def test_an_exact_match_stays() -> None:
    ranked = _matches("GPL-1.0-only", "GPL-2.0-or-later", exact="GPL-1.0-only")
    assert _ids(held_to_notice(ranked, GRANT_2, False)) == _ids(ranked)
