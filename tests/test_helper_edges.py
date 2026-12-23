# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Edges of three helpers: a bare deprecated ID that ``as-written`` keeps, a
family without a version, a fingerprint write that fails."""
# pylint: disable=missing-function-docstring,protected-access

import sqlite3
from pathlib import Path

import pytest
from conftest import GivenWarnings
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from db_variants import make_ready_file_db, writer
from sqlite_closing import committing

from licenseid import fingerprintstore
from licenseid.database import LicenseDatabase
from licenseid.idoptions import upgraded_options
from licenseid.variantstated import _family_pattern


def test_as_written_keeps_a_bare_id_and_upgrades_a_plus(given: GivenWarnings) -> None:
    options = upgraded_options(
        {"exclude": ["GPL-2.0", "GPL-2.0+"], "variant": "as-written"}
    )
    assert options["exclude"] == ["GPL-2.0", "GPL-2.0-or-later"]
    assert given.lines() == (
        "WARNING: option: deprecated ID: exclude GPL-2.0+; using GPL-2.0-or-later\n"
    )


@pytest.mark.parametrize(
    ("value", "found"),
    [("under MIT here", 1), ("MIT, MIT", 2), ("XMIT", 0), ("a.MIT", 0)],
)
def test_a_family_without_a_version_is_its_word(value: str, found: int) -> None:
    assert len(_family_pattern("MIT").findall(value)) == found


def test_a_failed_fingerprint_write_keeps_the_old_rows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    db = LicenseDatabase(str(make_ready_file_db(tmp_path / "l.db")))
    with committing(db.db_path) as conn:  # a row the DELETE would take
        conn.execute("INSERT INTO license_fingerprints VALUES ('MIT', 'a b c', 1.0)")
        before = conn.execute("SELECT * FROM license_fingerprints").fetchall()
    monkeypatch.setattr(
        fingerprintstore, "compute_idf_fingerprints", lambda _: [("x",)]
    )
    with pytest.raises(sqlite3.ProgrammingError), writer(db.db_path) as conn:
        fingerprintstore.write_fingerprints(conn)
    with committing(db.db_path) as conn:
        assert conn.execute("SELECT * FROM license_fingerprints").fetchall() == before
    capsys.readouterr()
