# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``update`` writes the rows, their fingerprints and the version in one
transaction: no open sees the rows without the rest, and a failure leaves the
file as it was."""

import contextlib
import sqlite3
from pathlib import Path
from unittest import mock

import pytest
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from release_fakes import (
    POPULARITY_CSV,
    release_tarball,
    serve,
    tarball_url,
    version_json,
)

from licenseid import spdx_source
from licenseid.database import LicenseDatabase
from licenseid.dbcheck import check_database_ready
from licenseid.dbconnection import Connections
from licenseid.errors import LicenseIdError
from licenseid.fingerprintstore import FingerprintRow, write_fingerprints

# The steps of `update`, called on their own: their warnings are printed as
# the command prints them, in order with its progress lines.
pytestmark = pytest.mark.usefixtures("printed")

_LOCKED = sqlite3.OperationalError("database is locked")


def _serve(monkeypatch: pytest.MonkeyPatch) -> None:
    """The upstream sources of the 9.99 release (``release_fakes``)."""
    serve(
        monkeypatch,
        {
            spdx_source.LICENSES_JSON_URL: version_json(),
            spdx_source.POPULARITY_DATA_URL: POPULARITY_CSV,
            tarball_url(): release_tarball(),
        },
    )


def _stamps(path: Path) -> dict[str, str]:
    """The metadata rows of the file at *path*, read by a connection of their
    own."""
    with contextlib.closing(sqlite3.connect(path)) as conn:
        return dict(conn.execute("SELECT key, value FROM db_metadata").fetchall())


def _rows(path: Path) -> dict[str, list[tuple[object, ...]]]:
    """Every row of the metadata, licences, texts, postings and fingerprints
    of the file at *path*, with their rowids."""
    tables = (
        "db_metadata",
        "licenses",
        "license_texts",
        "text_postings",
        "license_fingerprints",
    )
    with contextlib.closing(sqlite3.connect(path)) as conn:
        return {
            table: conn.execute(f"SELECT rowid, * FROM {table}").fetchall()
            for table in tables
        }


def test_a_fresh_open_during_an_update_sees_the_file_as_it_was(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """While the fingerprints are written the rows are not committed: another
    open still reads the ready file of the last update, not a file it refuses
    as ``empty`` (the rows committed without their version)."""
    path = tmp_path / "licenses.db"
    db = LicenseDatabase(str(path))
    _serve(monkeypatch)
    assert db.update_from_remote()
    before = _stamps(path)
    seen: list[dict[str, str]] = []

    def write(conn: sqlite3.Connection, rows: list[FingerprintRow]) -> None:
        check_database_ready(path)  # raises on a file it refuses
        seen.append(_stamps(path))
        write_fingerprints(conn, rows)

    with mock.patch(
        "licenseid.database.write_fingerprints", autospec=True, side_effect=write
    ):
        assert db.update_from_remote(force=True)
    assert seen == [before]
    after = _stamps(path)
    assert after["last_update_datetime"] != before["last_update_datetime"]
    assert after["license_list_version"] == before["license_list_version"]


def test_a_failed_fingerprint_write_leaves_a_database_update_does_not_skip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A lock that fails their write rolls the rows back too: no version is
    stamped, so the next plain update does not skip the file."""
    path = tmp_path / "licenses.db"
    db = LicenseDatabase(str(path))
    _serve(monkeypatch)
    with (
        mock.patch(
            "licenseid.database.write_fingerprints", autospec=True, side_effect=_LOCKED
        ),
        pytest.raises(LicenseIdError, match="update failed"),
    ):
        db.update_from_remote()
    assert not db.get_metadata().get("license_list_version")
    assert db.update_from_remote()  # not skipped
    assert db.get_metadata().get("license_list_version")


def test_a_failed_update_leaves_the_file_as_it_was(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``update --version <old>`` never finds a half-updated database: the
    rows, the fingerprints and the version of the last update stay."""
    path = tmp_path / "licenses.db"
    db = LicenseDatabase(str(path))
    _serve(monkeypatch)
    assert db.update_from_remote()
    with contextlib.closing(sqlite3.connect(path)) as conn:
        conn.execute(
            "UPDATE db_metadata SET value = '1.0' WHERE key = 'license_list_version'"
        )
        conn.commit()
    before = _rows(path)
    with (
        mock.patch(
            "licenseid.database.write_fingerprints", autospec=True, side_effect=_LOCKED
        ),
        pytest.raises(LicenseIdError),
    ):
        db.update_from_remote(force=True)
    assert _rows(path) == before


def test_the_version_is_written_in_the_transaction_of_the_rows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """No commit between the licence rows and the version: a version marks a
    finished update (``dbcheck``), and an open in between finds the file
    ``empty``."""
    statements: list[tuple[int, str]] = []
    connect = Connections.connect

    def traced(self: Connections, *args: bool, **kwargs: bool) -> sqlite3.Connection:
        conn = connect(self, *args, **kwargs)
        number = len(statements)  # one per connection, never reused
        conn.set_trace_callback(lambda sql: statements.append((number, sql)))
        return conn

    db = LicenseDatabase(str(tmp_path / "licenses.db"))
    _serve(monkeypatch)
    with mock.patch.object(Connections, "connect", traced):
        assert db.update_from_remote()
    rows = next(i for i, (_, sql) in enumerate(statements) if "INTO licenses (" in sql)
    (stamp,) = [
        i for i, (_, sql) in enumerate(statements) if "'license_list_version'," in sql
    ]
    writer = statements[rows][0]
    assert statements[stamp][0] == writer
    ends = [
        sql
        for number, sql in statements[rows:stamp]
        if number == writer and sql.split()[0].upper() in ("COMMIT", "END", "BEGIN")
    ]
    assert ends == []
