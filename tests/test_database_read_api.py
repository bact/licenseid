# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The reads of ``LicenseDatabase`` that ``docs/python-api.md`` calls stable
(Pitloom's finding 9, roadmap item 80): the List's version, its IDs and
names, one licence's details. The page and the database are held to one
table."""

# pylint: disable=redefined-outer-name,missing-function-docstring

import re
from pathlib import Path

import pytest
from packaged_list import database_of, fixture_bundle

from licenseid import LicenseDatabase

PAGE = Path(__file__).parent.parent / "docs" / "python-api.md"
# The call as the page writes it, and the keys the page promises.
STABLE = {
    "get_metadata()": ("license_list_version", "release_date"),
    "get_all_names_and_ids()": ("license_id", "name", "is_deprecated"),
    "get_license_details(license_id)": (
        "license_id",
        "name",
        "is_deprecated",
        "superseded_by",
        "is_spdx",
        "is_osi_approved",
        "is_fsf_libre",
    ),
}


@pytest.fixture(scope="module")
def db(tmp_path_factory: pytest.TempPathFactory) -> LicenseDatabase:
    path = tmp_path_factory.mktemp("read-api") / "licenses.db"
    database_of(fixture_bundle(), path)
    return LicenseDatabase(path, create=False)


def test_the_page_promises_these_calls_and_keys_and_no_other() -> None:
    row = re.compile(r"^\| `(get_[^`]+)` \| [^|]+ \| (.+) \|$", re.MULTILINE)
    rows = row.findall(PAGE.read_text(encoding="utf-8"))
    promised = {call: tuple(re.findall(r"`([a-z_]+)`", keys)) for call, keys in rows}
    assert promised == STABLE


def test_the_version_of_the_list(db: LicenseDatabase) -> None:
    metadata = db.get_metadata()
    assert metadata["license_list_version"] == "3.29.0"
    assert metadata["release_date"].startswith("2026-")
    assert set(STABLE["get_metadata()"]) <= set(metadata)


def test_the_ids_and_names_of_the_list(db: LicenseDatabase) -> None:
    rows = db.get_all_names_and_ids()
    assert all(set(STABLE["get_all_names_and_ids()"]) <= set(row) for row in rows)
    found = {row["license_id"]: (row["name"], row["is_deprecated"]) for row in rows}
    assert len(found) == len(rows) > 700
    assert found["MIT"] == ("MIT License", False)
    assert found["GFDL-1.3"] == ("GNU Free Documentation License v1.3", True)
    assert "Classpath-exception-2.0" not in found


@pytest.mark.parametrize(
    ("asked", "expected"),
    [
        ("MIT", ("MIT", "MIT License", False, None)),
        (" mit ", ("MIT", "MIT License", False, None)),
        ("GFDL-1.3", ("GFDL-1.3", "GNU Free Documentation License v1.3", True, None)),
        (
            "StandardML-NJ",
            ("StandardML-NJ", "Standard ML of New Jersey License", True, "SMLNJ"),
        ),
    ],
)
def test_the_details_of_one_licence(
    db: LicenseDatabase, asked: str, expected: tuple[object, ...]
) -> None:
    """The fixture List says nothing of OSI or the FSF: a flag is a bool."""
    found = db.get_license_details(asked)
    assert found is not None
    details = dict(found)
    keys = STABLE["get_license_details(license_id)"]
    assert tuple(details[key] for key in keys[:4]) == expected
    assert details["is_spdx"] is True
    assert {type(details[key]) for key in keys[4:]} == {bool}


def test_an_unknown_id_has_no_details(db: LicenseDatabase) -> None:
    assert db.get_license_details("No-Such-ID") is None
