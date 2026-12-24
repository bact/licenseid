# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``resolve()`` reads the List name of a deprecated ID as it reads the ID
(roadmap item 80, finding 6); ``detect()`` does not take that reading for a
whole input, a field or a tag, and answers as it did (0.10.0).

The List is the 3.29.0 one of the fixtures (``conftest.bundle_db``): 32
deprecated licence IDs, 13 of which share their name with an ID in use (the
ID in use is read), 19 of which do not. Of the 19, 0.10.0 read 5 by the prose
rule and refused 14.
"""
# pylint: disable=missing-function-docstring

import pytest
from conftest import GivenWarnings
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from packaged_list import fixture_bundle, fixture_data, masked
from release_fakes import ship

from licenseid import LicenseDatabase, resolve
from licenseid.detector import LicenseDetector
from licenseid.listindex import packaged_index
from licenseid.listlookup import NamesInUse, ids_named
from licenseid.listrules import active_ids_by_name, deprecated_ids_by_name
from licenseid.resolver import resolve_with
from licenseid.resolvertypes import Resolution

#: The names 0.10.0 refused, each with its deprecated ID.
REFUSED = {
    "Affero General Public License v1.0": "AGPL-1.0",
    "GNU Affero General Public License v3.0": "AGPL-3.0",
    "GNU Free Documentation License v1.1": "GFDL-1.1",
    "GNU Free Documentation License v1.2": "GFDL-1.2",
    "GNU Free Documentation License v1.3": "GFDL-1.3",
    "GNU General Public License v2.0 w/Autoconf exception": (
        "GPL-2.0-with-autoconf-exception"
    ),
    "GNU General Public License v2.0 w/Bison exception": (
        "GPL-2.0-with-bison-exception"
    ),
    "GNU General Public License v2.0 w/Classpath exception": (
        "GPL-2.0-with-classpath-exception"
    ),
    "GNU General Public License v2.0 w/Font exception": "GPL-2.0-with-font-exception",
    "GNU General Public License v2.0 w/GCC Runtime Library exception": (
        "GPL-2.0-with-GCC-exception"
    ),
    "GNU General Public License v3.0 w/Autoconf exception": (
        "GPL-3.0-with-autoconf-exception"
    ),
    "GNU General Public License v3.0 w/GCC Runtime Library exception": (
        "GPL-3.0-with-GCC-exception"
    ),
    "bzip2 and libbzip2 License v1.0.5": "bzip2-1.0.5",
    "wxWindows Library License": "wxWindows",
}

#: The names 0.10.0 read already, by the prose rule.
READ = {
    "BSD 2-Clause FreeBSD License": "BSD-2-Clause-FreeBSD",
    "BSD 2-Clause NetBSD License": "BSD-2-Clause-NetBSD",
    "Net-SNMP License": "Net-SNMP",
    "Nunit License": "Nunit",
    "eCos license version 2.0": "eCos-2.0",
}

NAMES = {**REFUSED, **READ}

#: The forms a name is read in as its ID is in the same form.
_FORMS = [
    "{}",
    "{}+",
    "{} or any later version",
    "{} (or later)",
    "{} WITH Classpath-exception-2.0",
]


def _answer(result: Resolution) -> tuple[str | None, str, str, list[str]]:
    return (
        result["expression"],
        result["category"],
        result["trust"],
        result["candidates"],
    )


def _steps(result: Resolution) -> list[str]:
    return [entry["kind"] for entry in result["steps"]]


def test_the_list_has_these_deprecated_names_and_no_other() -> None:
    licenses = fixture_data().licenses
    in_use, deprecated = active_ids_by_name(licenses), deprecated_ids_by_name(licenses)
    assert len({i for ids in deprecated.values() for i in ids}) == 32
    alone = {name: ids for name, ids in deprecated.items() if name not in in_use}
    assert alone == {name.casefold(): [i] for name, i in NAMES.items()}
    assert len(REFUSED) == 14
    assert len(deprecated) - len(alone) == 13


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("form", _FORMS)
def test_a_deprecated_name_is_read_as_its_id_is(
    bundle_db: LicenseDatabase, name: str, form: str
) -> None:
    named = resolve(form.format(name), bundle_db)
    written = resolve(form.format(NAMES[name]), bundle_db)
    assert named["expression"] is not None
    assert _answer(named) == _answer(written)
    assert "listed_name" in _steps(named)
    assert NAMES[name] in [
        e["to"] for e in named["steps"] if e["kind"] == "listed_name"
    ]


@pytest.mark.parametrize(
    ("name", "answer"),
    [
        (
            "GNU Affero General Public License v3.0",
            (
                "AGPL-3.0",
                "assumed_only",
                "none",
                ["AGPL-3.0-only", "AGPL-3.0-or-later"],
            ),
        ),
        (
            "gnu free documentation license  v1.3",  # case, a run of spaces
            (
                "GFDL-1.3",
                "assumed_only",
                "none",
                ["GFDL-1.3-only", "GFDL-1.3-or-later"],
            ),
        ),
        (
            "GNU General Public License v2.0 w/Classpath exception",
            (
                "GPL-2.0-with-classpath-exception",
                "deprecated_ambiguous",
                "list_data",
                [],
            ),
        ),
        (
            "wxWindows Library License",
            ("wxWindows", "deprecated_ambiguous", "list_data", []),
        ),
    ],
    ids=["agpl", "gfdl-spaced", "with", "wxwindows"],
)
def test_the_answer_of_a_deprecated_name_is_its_ids_answer(
    bundle_db: LicenseDatabase, name: str, answer: tuple[str, str, str, list[str]]
) -> None:
    """Written out, so the rows above cannot agree on a wrong answer."""
    got = resolve(name, bundle_db)
    assert _answer(got) == answer
    assert _steps(got) == ["listed_name"]


def test_a_name_of_an_id_in_use_too_is_the_id_in_use(
    bundle_db: LicenseDatabase,
) -> None:
    licenses = fixture_data().licenses
    in_use, deprecated = active_ids_by_name(licenses), deprecated_ids_by_name(licenses)
    shared = sorted(set(in_use) & set(deprecated))
    assert len(shared) == 13
    for name in shared:
        got = resolve(name, bundle_db)
        assert [got["expression"]] == in_use[name], name
        assert ids_named(bundle_db, name) == in_use[name]
    only = resolve("GNU General Public License v2.0 only", bundle_db)
    assert (only["expression"], only["category"]) == ("GPL-2.0-only", "listed_name")


@pytest.mark.parametrize(
    ("value", "expression", "category"),
    [
        # A name in use whose first words are a deprecated name: the whole
        # name is read, not the head and a grant after it.
        (
            "GNU Affero General Public License v3.0 or later",
            "AGPL-3.0-or-later",
            "listed_name",
        ),
        (
            "GNU Affero General Public License v3.0 or later.",
            "AGPL-3.0-or-later",
            "separator",
        ),
        (
            "GNU Free Documentation License v1.3 or later",
            "GFDL-1.3-or-later",
            "listed_name",
        ),
        ("GNU Free Documentation License v1.3 only", "GFDL-1.3-only", "listed_name"),
        # A grant after a deprecated name is the grant of its ID.
        (
            "GNU Free Documentation License v1.3 or newer",
            "GFDL-1.3-or-later",
            "stated_qualifier",
        ),
        (
            "GNU Free Documentation License v1.3+",
            "GFDL-1.3-or-later",
            "plus_to_or_later",
        ),
        ("wxWindows Library License or later", "wxWindows+", "deprecated_ambiguous"),
        ("GNU Free Documentation License v1.3 or later or later", None, "malformed"),
        # As an operand a name of several words is refused, as one in use is.
        ("MIT OR GNU Free Documentation License v1.3", None, "unresolved"),
        ("MIT OR GNU Free Documentation License v1.3 only", None, "unresolved"),
        ("*GNU Free Documentation License v1.3*", None, "unresolved"),
    ],
    ids=lambda v: v[-24:] if isinstance(v, str) else None,
)
def test_a_grant_or_a_mark_beside_a_deprecated_name(
    bundle_db: LicenseDatabase, value: str, expression: str | None, category: str
) -> None:
    got = resolve(value, bundle_db)
    assert (got["expression"], got["category"]) == (expression, category)


@pytest.mark.parametrize("name", NAMES)
def test_a_deprecated_name_is_read_the_same_without_a_database(
    monkeypatch: pytest.MonkeyPatch, bundle_db: LicenseDatabase, name: str
) -> None:
    ship(monkeypatch, fixture_bundle())
    for form in _FORMS:
        value = form.format(name)
        with_db, without = resolve(value, bundle_db), resolve(value, source="packaged")
        assert without["lists"][0]["source"] == "packaged"
        assert with_db["expression"] is not None
        assert masked(with_db) == masked(without), value


def test_the_lookups_of_a_database_and_of_the_packaged_list_agree(
    monkeypatch: pytest.MonkeyPatch, bundle_db: LicenseDatabase
) -> None:
    ship(monkeypatch, fixture_bundle())
    by_name = bundle_db.get_ids_by_name(deprecated=True)
    assert len(by_name) == 32
    assert by_name["gnu free documentation license v1.3"] == ["GFDL-1.3"]
    assert not set(by_name["gnu general public license v2.0 only"]) & set(
        bundle_db.get_ids_by_name()["gnu general public license v2.0 only"]
    )
    assert by_name == deprecated_ids_by_name(fixture_data().licenses)
    index = packaged_index()
    assert index is not None
    for deprecated in (False, True):
        assert index.get_ids_by_name(deprecated=deprecated) == (
            bundle_db.get_ids_by_name(deprecated=deprecated)
        )


def test_names_in_use_hides_only_the_deprecated_names(
    bundle_db: LicenseDatabase,
) -> None:
    names = NamesInUse(bundle_db)
    assert bundle_db.get_ids_by_name(deprecated=True)
    assert not names.get_ids_by_name(deprecated=True)
    assert names.get_ids_by_name() == bundle_db.get_ids_by_name()
    assert names.get_license_details("gfdl-1.3") == bundle_db.get_license_details(
        "gfdl-1.3"
    )
    assert names.get_exception_details("classpath-exception-2.0")
    assert names.get_deprecated_mappings() == bundle_db.get_deprecated_mappings()
    assert names.get_metadata() == bundle_db.get_metadata()
    assert names.get_names_by_key(str.lower) == bundle_db.get_names_by_key(str.lower)
    assert names.get_ids_by_url(str.lower) == bundle_db.get_ids_by_url(str.lower)
    for name in REFUSED:  # as 0.10.0 read them
        refused = resolve_with(names, name)
        assert refused["expression"] is None
        assert (refused["reason"] or "").startswith(f"not found: {name[:40]}")
    for value in ("MIT", "Apache License 2.0", "GPL-2.0", "GPL-2.0+ OR MIT"):
        assert resolve_with(names, value) == resolve_with(bundle_db, value)


# -- detect() answers as it did -------------------------------------------

_VARIANT = "input: variant not stated: {0}; using {0}-only"
_SHORT = "input: too few words for text: {}"

#: What 0.10.0 answered for each name as a whole input, on this List (whose
#: texts are ``The text of <name>.``: so the two ten-word names match a text):
#: the expression, the method, ``exact`` and the warning.
DETECTED: dict[str, tuple[str | None, str | None, bool | None, str | None]] = {
    "Affero General Public License v1.0": (
        "AGPL-1.0-only", "name", False, _VARIANT.format("AGPL-1.0"),
    ),
    "GNU Affero General Public License v3.0": (
        "AGPL-3.0-only", "name", False, _VARIANT.format("AGPL-3.0"),
    ),
    "GNU Free Documentation License v1.1": (
        "GFDL-1.1-only", "name", False, _VARIANT.format("GFDL-1.1"),
    ),
    "GNU Free Documentation License v1.2": (
        "GFDL-1.2-only", "name", False, _VARIANT.format("GFDL-1.2"),
    ),
    "GNU Free Documentation License v1.3": (
        "GFDL-1.3-only", "name", False, _VARIANT.format("GFDL-1.3"),
    ),
    "GNU General Public License v2.0 w/GCC Runtime Library exception": (
        "GPL-2.0-with-GCC-exception", "text", False, None,
    ),
    "GNU General Public License v3.0 w/GCC Runtime Library exception": (
        "GPL-3.0-with-GCC-exception", "text", False, None,
    ),
    "BSD 2-Clause FreeBSD License": ("BSD-2-Clause-FreeBSD", "name", True, None),
    "BSD 2-Clause NetBSD License": ("BSD-2-Clause-NetBSD", "name", True, None),
    "Net-SNMP License": ("Net-SNMP", "name", True, None),
    "Nunit License": ("Nunit", "name", True, None),
    "eCos license version 2.0": ("eCos-2.0", "name", True, None),
}  # fmt: skip

#: Forms of a name as a whole input, a field and a tag, with 0.10.0's answer.
_DETECTED_FORMS: list[tuple[str, str | None, str | None, bool | None, str | None]] = [
    ('"GNU Free Documentation License v1.3"', "GFDL-1.3-only", "name", False,
     _VARIANT.format("GFDL-1.3")),
    ("GNU Free Documentation License v1.3.", "GFDL-1.3-only", "name", False,
     _VARIANT.format("GFDL-1.3")),
    ("*GNU Free Documentation License v1.3*", "GFDL-1.3-only", "name", False,
     _VARIANT.format("GFDL-1.3")),
    ("The GNU Free Documentation License v1.3", None, None, None,
     _SHORT.format("not found: The GNU Free Documentation License v1.3")),
    ("GNU Free Documentation License v1.3+", None, None, None,
     _SHORT.format("not found: GNU Free Documentation License v1.3+")),
    ("GNU Free Documentation License v1.3 or later", "GFDL-1.3-or-later", "name",
     True, None),
    ("MIT OR GNU Free Documentation License v1.3", None, None, None,
     _SHORT.format("operand not resolved: GNU Free Documentation License v1.3")),
    ("wxWindows Library License or later", None, None, None,
     _SHORT.format("not found: wxWindows Library License or later")),
    ("Nunit License.", "Nunit", "name", False, None),
    ("The Nunit License", "Nunit", "name", True, None),
    # A field and a tag declare the ID by its name, as they did; a field with
    # an end mark is not exact, as "MIT License." is not (roadmap item 83).
    ('{"license": "GNU Free Documentation License v1.3"}', "GFDL-1.3", "field",
     True, None),
    ('{"license": "GNU Free Documentation License v1.3."}', "GFDL-1.3", "field",
     False, None),
    ('{"license": "wxWindows Library License."}', "wxWindows", "field", False,
     None),
    ("SPDX-License-Identifier: GNU Free Documentation License v1.3", "GFDL-1.3",
     "tag", True, None),
    # A field the marker reader does not take is read as a whole input is:
    # no answer, where resolve() reads the name.
    ('{"license": "GNU Free Documentation License v1.3+"}', None, None, None, None),
    ('{"license": "(GNU Free Documentation License v1.3)"}', None, None, None, None),
    ('{"license": "wxWindows Library License or later"}', None, None, None, None),
]  # fmt: skip


def _detected(
    db: LicenseDatabase, text: str, given: GivenWarnings
) -> tuple[str | None, str | None, bool | None, str | None]:
    given.take()
    found = LicenseDetector(db.db_path).detect(text=text)
    lines = [str(w) for w in given.take()]
    assert len(lines) <= 1, lines
    warned = lines[0] if lines else None
    if not found:
        return None, None, None, warned
    top = found[0]
    return top["expression"], top["method"], top["exact"], warned


@pytest.mark.parametrize("name", NAMES)
def test_detect_answers_a_deprecated_name_as_it_did(
    bundle_db: LicenseDatabase, given: GivenWarnings, name: str
) -> None:
    expected = DETECTED.get(
        name, (None, None, None, _SHORT.format(f"not found: {name}"))
    )
    assert _detected(bundle_db, name, given) == expected
    assert resolve(name, bundle_db)["expression"] == NAMES[name]  # the two differ


@pytest.mark.parametrize(
    "row", _DETECTED_FORMS, ids=[row[0][:40] for row in _DETECTED_FORMS]
)
def test_detect_answers_a_form_of_a_deprecated_name_as_it_did(
    bundle_db: LicenseDatabase,
    given: GivenWarnings,
    row: tuple[str, str | None, str | None, bool | None, str | None],
) -> None:
    assert _detected(bundle_db, row[0], given) == row[1:]
