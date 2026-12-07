# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Licence families by trove classifier (``licenseid.trovefamilies``)."""
# pylint: disable=missing-function-docstring

import json
from pathlib import Path

import pytest

from licenseid import family_of, in_family
from licenseid.plusoperator import grant_stem
from licenseid.trovefamilies import FAMILY_MEMBERS, members
from licenseid.trovenames import TROVE_NAMES

_LIST = Path(__file__).parent / "fixtures" / "license-list" / "spdx-license-ids.json"
GPL = "GNU General Public License (GPL)"
GPL3 = "GNU General Public License v3 (GPLv3)"
GPL3_PLUS = "GNU General Public License v3 or later (GPLv3+)"
CC0 = "CC0 1.0 Universal (CC0 1.0) Public Domain Dedication"


def _list_stems() -> set[str]:
    rows = json.loads(_LIST.read_text(encoding="utf-8"))["licenses"]
    return {grant_stem(row[0]) for row in rows}


@pytest.mark.parametrize(
    ("licence", "families"),
    [
        ("BSD-3-Clause", ("BSD License",)),
        ("bsd-3-clause", ("BSD License",)),
        ("Apache-2.0", ("Apache Software License",)),
        ("PSF-2.0", ("Python Software Foundation License",)),
        ("MIT", ("MIT License",)),
        ("MIT-0", ("MIT No Attribution License (MIT-0)",)),
        ("0BSD", ("Zero-Clause BSD (0BSD)",)),
        ("GPL-3.0-only", (GPL, GPL3, GPL3_PLUS)),
        ("GPL-3.0-or-later", (GPL, GPL3, GPL3_PLUS)),
        ("GPL-3.0+", (GPL, GPL3, GPL3_PLUS)),
        (" GPL-1.0 ", (GPL,)),
        ("GFDL-1.3-no-invariants-only", ("GNU Free Documentation License (FDL)",)),
        ("EFL-2.0", ("Eiffel Forum License", "Eiffel Forum License (EFL)")),
        ("UPL-1.0", ("Universal Permissive License (UPL)",)),
        ("GPL-2.0-with-GCC-exception", ()),
        ("BSD-Protection", ()),
        ("LicenseRef-Mine", ()),
        ("NoSuchID", ()),
        ("MIT+", ("MIT License",)),
        ("MIT-only", ()),
        ("Apache-2.0-or-later", ()),
        ("GPL-3.0-only+", ()),
        ("GFDL-1.3-invariants", ()),
        ("GFDL-1.3-invariants-or-later", ("GNU Free Documentation License (FDL)",)),
        (
            "AGPL-3.0-only",
            (
                "GNU Affero General Public License v3",
                "GNU Affero General Public License v3 or later (AGPLv3+)",
            ),
        ),
        ("MIT++", ()),
        ("(MIT)", None),
        ("DocumentRef-a:LicenseRef-b", None),
        ("MIT/Apache-2.0", None),
        ("MIT\n", ("MIT License",)),
        ("MIT\nZlib", None),
        ("MIT OR Apache-2.0", None),
        ("GPL-2.0-only WITH Classpath-exception-2.0", None),
        ("MIT\tAND\tZlib", None),
        ("", None),
        ("  ", None),
    ],
)
def test_family_of(licence: str, families: tuple[str, ...] | None) -> None:
    assert family_of(licence) == families


@pytest.mark.parametrize(
    ("licence", "family", "answer"),
    [
        ("BSD-3-Clause", "BSD License", True),
        ("BSD-3-Clause", "License :: OSI Approved :: BSD License", True),
        ("Apache-2.0", "Apache Software License", True),
        ("MIT", "Apache Software License", False),
        ("MIT-0", "MIT License", False),
        ("GPL-3.0-only", GPL, True),
        ("GPL-3.0-only", GPL3, True),
        ("GPL-2.0-only", GPL3, False),
        ("CC0-1.0", f"License :: {CC0}", True),
        ("MIT", "OSI Approved", None),
        ("MIT", "Public Domain", None),
        ("MIT", "No Such License", None),
        ("MIT", "License :: BSD License", None),
        ("MIT OR BSD-3-Clause", "BSD License", None),
        ("MIT-only", "MIT License", False),
        ("(BSD-3-Clause)", "BSD License", None),
    ],
)  # fmt: skip
def test_in_family(licence: str, family: str, answer: bool | None) -> None:
    assert in_family(licence, family) is answer


def test_every_family_is_a_classifier_named_none() -> None:
    assert {TROVE_NAMES[name].reading for name in FAMILY_MEMBERS} == {"none"}


def test_every_member_is_the_stem_of_a_list_id() -> None:
    stems = _list_stems()
    missing = {m for name in TROVE_NAMES for m in members(name)} - stems
    assert not missing


def test_members_of_no_classifier() -> None:
    assert members("No Such License") == ()
    assert members("OSI Approved") == ()
    assert members("GNU General Public License v2 or later (GPLv2+)") == ("GPL-2.0",)
