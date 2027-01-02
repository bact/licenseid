# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A licence named with a clause that takes rights away from it, Commons
Clause (``licenseid.addedclause``, roadmap item 99; texts: ``test_added_clause``): no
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
        "Exc Name + CommonsClauseV1",
        "Exc Name + Commons_Clause_1.0",
        "Exc Name with Common Clause",
        "Exc Name with the Common's Clause",
        "Commons Clause + Exc Name",
        "Exc Name (Commons: Clause)",
        "Exc Name with Common_Clause",
        "Exc Name with Common/Clause",
        "Exc Name (https://commonsclause.com/)",
        "Exc Name.\n\n# The Commons\n# Clauses apply.",
        # A "no" or "not" beside it may be of something else, or of a limit.
        "Exc Name. Commercial use: No\nCommons Clause: Yes",
        "Exc Name, not valid without the Commons Clause",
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
        "Exc Name. See the Creative Commons clauses",
        "Exc Name of the commons. This clause applies",
        "Exc Name. The common clausewitz is a font",
        "Exc Name. An uncommon clause",
    ],
)
def test_another_clause_or_commons(db: LicenseDatabase, text: str) -> None:
    assert hits(db, text) == ["Exc-1.0"]
    assert _detected(db, text) == ["Exc-1.0"]
