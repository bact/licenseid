# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The family rows checked against the List names (``licenseid.familyrows``)."""
# pylint: disable=missing-function-docstring

import json
from collections.abc import Mapping
from pathlib import Path

import pytest

from licenseid.familyrows import FAMILIES, NOTICE_VARIANTS, WITH_EXCEPTION, Family
from licenseid.listlookup import fold_case
from licenseid.plusoperator import grant_stem
from licenseid.trovenames import TROVE_NAMES

_LISTS = Path(__file__).parent / "fixtures" / "license-list"
_LIST = _LISTS / "spdx-license-ids.json"


def _names() -> dict[str, list[str]]:
    """Each stem of a List ID to the List names of its IDs."""
    rows = json.loads(_LIST.read_text(encoding="utf-8"))["licenses"]
    names: dict[str, list[str]] = {}
    for spdx_id, name, *_ in rows:
        names.setdefault(grant_stem(spdx_id), []).append(" ".join(name.split()))
    return names


def unsupported(row: Family, names: Mapping[str, list[str]]) -> list[str]:
    """The members of *row* whose List names start with none of its stems,
    but for those its steward adds."""
    return [
        member
        for member in row.members
        if member not in row.by_steward
        and not all(name.startswith(row.stems) for name in names[member])
    ]


@pytest.mark.parametrize("family", sorted(FAMILIES))
def test_each_member_is_named_by_a_stem(family: str) -> None:
    assert not unsupported(FAMILIES[family], _names())


@pytest.mark.parametrize("family", sorted(FAMILIES))
def test_each_list_id_a_stem_names_is_typed(family: str) -> None:
    """The other way: no List ID whose name starts with a stem is left out,
    but for the deprecated IDs with an exception, read through
    ``WITH_EXCEPTION``. A List release that adds a name fails here."""
    row = FAMILIES[family]
    named = {
        member
        for member, names in _names().items()
        if fold_case(member) not in WITH_EXCEPTION
        and any(name.startswith(row.stems) for name in names)
    }
    assert sorted(named - set(row.members)) == []


@pytest.mark.parametrize(
    ("row", "left"),
    [
        (Family(("A-1",), ("Alpha License",)), []),
        (Family(("H",), ("BSD", "Hewlett-Packard BSD variant")), []),
        (Family(("C",), ("Alpha License",)), ["C"]),
        (Family(("P",), ("Alpha License",), steward="S", by_steward=("P",)), []),
        (Family(("CC-X",), ("Creative Commons",), source="list-prefix"), []),
    ],
)
def test_unsupported_reads_each_kind_of_row(row: Family, left: list[str]) -> None:
    names = {
        "A-1": ["Alpha License 1.0"],
        "H": ["Hewlett-Packard BSD variant license"],
        "C": ["Clarified Alpha License"],
        "P": ["Python License 2.0"],
        "CC-X": ["Creative Commons X"],
    }
    assert unsupported(row, names) == left


def test_a_steward_row_names_its_steward() -> None:
    for name, row in FAMILIES.items():
        assert set(row.by_steward) <= set(row.members), name
        assert (row.steward is None) == (not row.by_steward), name


def test_a_steward_adds_no_licence_another_family_names() -> None:
    names = _names()
    for name, row in FAMILIES.items():
        others = tuple(
            stem for other, o in FAMILIES.items() if other != name for stem in o.stems
        )
        for member in row.by_steward:
            assert not any(n.startswith(others) for n in names[member]), member


def test_a_family_name_is_a_classifier_or_a_list_prefix() -> None:
    for name, row in FAMILIES.items():
        if row.source == "classifier":
            assert name in TROVE_NAMES, name
        else:
            assert name not in TROVE_NAMES
            assert row.stems == (name,)


def test_only_a_gnu_classifier_is_a_line() -> None:
    lines = {name for name, row in FAMILIES.items() if row.line}
    assert lines == {
        "GNU General Public License v2 or later (GPLv2+)",
        "GNU Lesser General Public License v2 (LGPLv2)",
        "GNU Lesser General Public License v2 or later (LGPLv2+)",
    }


def test_each_id_with_an_exception_is_a_deprecated_gpl_id() -> None:
    rows = json.loads(_LIST.read_text(encoding="utf-8"))["licenses"]
    with_exception = {
        fold_case(spdx_id): name
        for spdx_id, name, deprecated, *_ in rows
        if deprecated and "exception" in spdx_id
    }
    assert with_exception.keys() == WITH_EXCEPTION.keys()
    for spdx_id, licence in WITH_EXCEPTION.items():
        assert spdx_id.startswith(fold_case(licence) + "-with-")
        assert with_exception[spdx_id].startswith("GNU General Public License")


def _pages() -> dict[str, set[str]]:
    """Each List ID, folded, to the pages the List gives it."""
    rows = json.loads((_LISTS / "spdx-see-also.json").read_text(encoding="utf-8"))
    pages: dict[str, set[str]] = {}
    for spdx_id, _, url in rows["urls"]:
        pages.setdefault(fold_case(spdx_id), set()).add(url)
    return pages


@pytest.mark.parametrize("variant", sorted(NOTICE_VARIANTS))
def test_a_notice_variant_shares_its_licences_page_and_name(variant: str) -> None:
    licence = NOTICE_VARIANTS[variant]
    assert _pages()[fold_case(variant)] & _pages()[fold_case(licence)]
    names = _names()
    assert names[variant][0].startswith(names[licence][0])
