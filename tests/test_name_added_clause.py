# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A licence named with a clause that takes rights away from it, Commons
Clause (``licenseid.namerules.names_an_added_clause``, roadmap item 99): no
answer, as the licence alone is not what the input states."""
# pylint: disable=missing-function-docstring,redefined-outer-name

import warnings
from collections.abc import Generator

import pytest
from matcher_db import Lic, seeded_db

from licenseid.database import LicenseDatabase
from licenseid.detector import LicenseDetector
from licenseid.normalize import normalize_text
from licenseid.shorttext import match_name_tier


@pytest.fixture(scope="module")
def db() -> Generator[LicenseDatabase, None, None]:
    for path in seeded_db("test_name_added_clause", [Lic("Exc-1.0", "Exc Name")]):
        yield LicenseDatabase(path)


def hits(db: LicenseDatabase, text: str) -> list[str]:
    """The IDs of the name hits above 1 that stand for *text*."""
    found = match_name_tier(db, normalize_text(text), text).found
    return [m["license_id"] for m in found if m["score"] > 1.0]


def _detected(db: LicenseDatabase, text: str) -> list[str | None]:
    """The expressions ``detect()`` answers, its warnings left aside."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return [m["expression"] for m in LicenseDetector(db.db_path).detect(text)]


@pytest.mark.parametrize(
    "text",
    [
        "Exc Name with the Commons Clause",
        "Exc Name with Commons-Clause",
        "Exc Name + CommonsClause",
        "Commons Clause + Exc Name",
        "Exc Name (https://commonsclause.com/)",
        "Exc Name.\n\n# The Commons\n# Clause applies.",
        # One mention denies it, the other does not.
        "Exc Name without Commons Clause, or Exc Name with Commons Clause",
        # A denial of something else.
        "Exc Name. You may not sell it: the Commons Clause",
        "Exc Name. Do not remove the Commons Clause",
        "Exc Name with the Commons Clause, which does not apply to tests",
        "Exc Name. The Commons Clause does not apply to tests",
    ],
)
def test_a_clause_added_to_the_licence(db: LicenseDatabase, text: str) -> None:
    """Commons Clause takes away the right to sell: not the licence named."""
    assert hits(db, text) == []
    assert not _detected(db, text)


@pytest.mark.parametrize(
    "text",
    [
        "Exc Name without the Commons Clause",
        "Exc Name, no Commons Clause",
        "Exc Name, not the Commons Clause",
        "Exc Name. It does not use the Commons Clause",
        "Exc Name. It doesn't include any Commons Clause",
        "Exc Name, never subject to the Commons Clause",
        "Exc Name. The Commons Clause does not apply",
        "Exc Name. The Commons Clause no longer applies",
        "Exc Name of the commons. This clause applies",
    ],
)
def test_a_clause_not_added_to_the_licence(db: LicenseDatabase, text: str) -> None:
    assert hits(db, text) == ["Exc-1.0"]
    assert _detected(db, text) == ["Exc-1.0"]
