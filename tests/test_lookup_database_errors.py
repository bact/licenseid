# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A database that fails after the matcher is built.

A lookup opens its connection read-only, so it never re-creates a deleted
file, and a SQLite failure surfaces as ``DatabaseNotReadyError``.
"""

# pylint: disable=missing-function-docstring,protected-access

import contextlib
import os
import shutil
import sqlite3
from collections.abc import Callable
from pathlib import Path
from typing import Any
from unittest import mock

import pytest
from conftest import GivenWarnings, posix_only
from db_asserts import (  # noqa: F401  # pylint: disable=unused-import
    HOLD_PROBE,
    SCAN_PROBE,
    UPDATE_ACTION,
    run_after_cut,
    safe_home,
)
from db_variants import (
    BREAKERS,
    IS_ROOT,
    corrupt_db,
    make_ready_file_db,
    writer,
)
from release_fakes import release_bundle, ship

import licenseid
from licenseid import DatabaseNotReadyError, LicenseDetector, spdx_source
from licenseid.database import LicenseDatabase
from licenseid.dbcheck import lookup_error
from licenseid.dbconnection import Connections
from licenseid.errors import InvalidInputError, LicenseIdError
from licenseid.textdiff import diff_pair


@pytest.fixture(name="matcher_db")
def _matcher_db(tmp_path: Path) -> tuple[LicenseDetector, Path]:
    path = make_ready_file_db(tmp_path / "b.db")
    matcher = LicenseDetector(db_path=str(path))
    assert matcher.detect(license_id="MIT")
    return matcher, path


@pytest.mark.parametrize("break_db", BREAKERS, ids=lambda f: f.__name__)
def test_lookup_after_failure_is_database_not_ready(
    matcher_db: tuple[LicenseDetector, Path],
    break_db: Callable[[Path], None],
) -> None:
    matcher, path = matcher_db
    break_db(path)
    with pytest.raises(DatabaseNotReadyError) as info:
        matcher.detect(license_id="MIT")
    message = str(info.value)
    assert message.startswith(f"database: unreadable: {path}: "), message
    # update rebuilds a missing or empty database, not a file that is not one
    repairable = break_db is not corrupt_db
    assert message.endswith(UPDATE_ACTION) is repairable, message
    assert "\n" not in message
    assert isinstance(info.value.__cause__, sqlite3.Error)


LOOKUPS: list[dict[str, Any]] = [
    {"license_id": "MIT"},
    {"text": "MIT"},  # Tier 0: reads every name and ID
    {"text": "Apache License 2.0 text of some length"},
    {"text": "SPDX-License-Identifier: MIT"},
]


@pytest.mark.parametrize("lookup", LOOKUPS, ids=lambda d: str(d)[:40])
def test_lookup_does_not_recreate_a_deleted_database(
    tmp_path: Path, lookup: dict[str, Any]
) -> None:
    path = make_ready_file_db(tmp_path / "d.db")
    matcher = LicenseDetector(db_path=str(path))
    path.unlink()
    with pytest.raises(DatabaseNotReadyError):
        matcher.detect(**lookup)
    assert not path.exists()
    with pytest.raises(DatabaseNotReadyError, match="database: not found"):
        LicenseDetector(db_path=str(path))


def _fingerprint(path: Path) -> tuple[bytes, int]:
    return path.read_bytes(), path.stat().st_mtime_ns


NORM_READS: dict[str, Callable[[str], object]] = {
    "names": lambda p: LicenseDatabase(p, create=False).get_all_names_and_ids(),
    "detect": lambda p: LicenseDetector(p).detect(text="MIT License"),
}


@pytest.mark.parametrize("read", sorted(NORM_READS))
@pytest.mark.parametrize("column", ["norm_license_id", "norm_name"])
def test_rows_without_norm_columns_are_not_ready_and_not_written(
    tmp_path: Path, column: str, read: str
) -> None:
    """A lookup never writes and fills nothing in memory: a row without its
    normalised columns, which ``update`` always writes, is ``empty`` where
    the names are read (no pass of its own at opening)."""
    path = make_ready_file_db(tmp_path / "e.db")
    with writer(path) as conn:
        conn.execute(f"UPDATE licenses SET {column} = NULL WHERE license_id = 'MIT'")
    before = _fingerprint(path)
    LicenseDatabase(str(path), create=False)  # opening reads no names
    with pytest.raises(DatabaseNotReadyError) as raised:
        NORM_READS[read](str(path))
    assert str(raised.value) == f"database: empty: {path}{UPDATE_ACTION}"
    assert _fingerprint(path) == before, "the lookup wrote to the database"


@pytest.mark.parametrize("column", ["norm_license_id", "norm_name"])
def test_update_rebuilds_rows_without_norm_columns_at_their_release(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, given: GivenWarnings, column: str
) -> None:
    """``update`` judges the norm columns the lookups judge at their read: a
    file that holds the release asked for is built again, not skipped."""
    path = make_ready_file_db(tmp_path / "e.db")
    with writer(path) as conn:
        conn.execute(f"UPDATE licenses SET {column} = NULL")
        version = conn.execute(
            "SELECT value FROM db_metadata WHERE key = 'license_list_version'"
        ).fetchone()[0]
    ship(monkeypatch, release_bundle(version))
    db = LicenseDatabase(str(path))
    assert db.update_from_remote(source="packaged", use_cache=False)
    given.take()  # popularity.csv: missing
    assert db.get_all_names_and_ids()


def test_a_read_failing_during_update_is_an_update_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = make_ready_file_db(tmp_path / "u.db")
    db = LicenseDatabase(str(path))
    real = Connections.connect

    def failing_read(
        self: Connections, write: bool = False, any_thread: bool = False
    ) -> Any:
        if not write:
            raise sqlite3.OperationalError("disk I/O error")
        return real(self, write=write, any_thread=any_thread)

    # No network: the version is known, so the first thing update does is read.
    version_info = mock.create_autospec(
        spdx_source.get_version_info, return_value=("9.99", None, "cache")
    )
    monkeypatch.setattr(spdx_source, "get_version_info", version_info)
    monkeypatch.setattr(Connections, "connect", failing_read)
    with pytest.raises(LicenseIdError) as info:
        db.update_from_remote()
    assert not isinstance(info.value, DatabaseNotReadyError)
    assert (
        str(info.value) == "database: update failed: OperationalError: disk I/O error"
    )
    cause = info.value.__cause__
    assert isinstance(cause, DatabaseNotReadyError)
    assert isinstance(cause.__cause__, sqlite3.OperationalError)


def test_the_open_uri_is_fixed_at_construction(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A relative path names the file it named when the database was made, not
    the one a later chdir would make it name."""
    (tmp_path / "one").mkdir()
    (tmp_path / "two").mkdir()
    make_ready_file_db(tmp_path / "one" / "x.db")
    monkeypatch.chdir(tmp_path / "one")
    connections = Connections("x.db", False)
    monkeypatch.chdir(tmp_path / "two")
    with contextlib.closing(connections.connect()) as conn:
        assert conn.execute("SELECT count(*) FROM licenses").fetchone()[0] > 0
    assert not (tmp_path / "two" / "x.db").exists()


@pytest.mark.parametrize(
    "path",
    ["file:%FF.db", "file://localhost/x.db", "file:a.db?vfs=unix", "file:///C:/x.db"],
)
def test_connections_can_be_made_for_an_odd_path(path: str) -> None:
    """The URI is built at construction, so it must not raise for any path
    the readiness check lets through."""
    assert Connections(path, True, label=path).label == path


def test_a_direct_database_read_raises_database_not_ready(tmp_path: Path) -> None:
    path = make_ready_file_db(tmp_path / "i.db")
    db = LicenseDatabase(str(path))
    path.unlink()
    with pytest.raises(DatabaseNotReadyError, match="database: unreadable"):
        db.get_metadata()
    assert not path.exists()


@pytest.mark.parametrize(
    ("message", "action"),
    [
        ("no such table: licenses", True),
        ("unable to open database file", True),
        ("file is not a database", False),
        ("database disk image is malformed", False),
        ("database is locked", False),
        ("attempt to write a readonly database", False),
    ],
)
def test_action_only_for_an_unreadable_file(message: str, action: bool) -> None:
    error = lookup_error("x.db", sqlite3.OperationalError(message))
    assert str(error).endswith(UPDATE_ACTION) is action, str(error)


@pytest.mark.parametrize("method", ["is_spdx", "is_osi", "is_fsf"])
def test_predicates_raise_database_not_ready(
    matcher_db: tuple[LicenseDetector, Path], method: str
) -> None:
    matcher, path = matcher_db
    path.unlink()
    with pytest.raises(DatabaseNotReadyError):
        getattr(matcher, method)(license_id="MIT")


def test_diff_pair_raises_database_not_ready(
    matcher_db: tuple[LicenseDetector, Path],
) -> None:
    matcher, path = matcher_db
    path.unlink()
    with pytest.raises(DatabaseNotReadyError):
        diff_pair(matcher.markers, "MIT", "MIT")


@pytest.mark.parametrize(
    "error",
    [
        sqlite3.Error,
        sqlite3.DatabaseError,
        sqlite3.OperationalError,
        sqlite3.IntegrityError,
        sqlite3.DataError,
        sqlite3.InternalError,
        sqlite3.NotSupportedError,
        sqlite3.ProgrammingError,
        sqlite3.InterfaceError,
    ],
)
def test_every_sqlite_error_is_wrapped(
    matcher_db: tuple[LicenseDetector, Path], error: type[sqlite3.Error]
) -> None:
    matcher, _ = matcher_db
    with (
        mock.patch.object(
            Connections, "connect", side_effect=error("multi\nline detail")
        ),
        pytest.raises(DatabaseNotReadyError) as info,
    ):
        matcher.detect(license_id="MIT")
    assert "\n" not in str(info.value)
    assert isinstance(info.value.__cause__, error)


def test_locked_database_names_no_command(
    matcher_db: tuple[LicenseDetector, Path],
) -> None:
    matcher, _ = matcher_db
    with (
        mock.patch.object(
            Connections,
            "connect",
            side_effect=sqlite3.OperationalError("database is locked"),
        ),
        pytest.raises(DatabaseNotReadyError) as info,
    ):
        matcher.detect(license_id="MIT")
    assert "database is locked" in str(info.value)
    assert "licenseid update" not in str(info.value)


def test_invalid_input_stays_invalid_input(
    matcher_db: tuple[LicenseDetector, Path],
) -> None:
    matcher, _ = matcher_db
    with pytest.raises(InvalidInputError):
        matcher.detect(license_id="MIT OR Apache-2.0")


@posix_only  # chmod only sets a read-only flag on Windows
@pytest.mark.skipif(IS_ROOT, reason="root ignores file permissions")
def test_a_normal_lookup_still_works_read_only(tmp_path: Path) -> None:
    path = make_ready_file_db(tmp_path / "ok.db")
    path.chmod(0o444)
    matcher = LicenseDetector(db_path=str(path))
    assert matcher.detect(license_id="MIT")[0]["expression"] == "MIT"


def test_copied_database_is_independent(tmp_path: Path) -> None:
    a = make_ready_file_db(tmp_path / "a.db")
    b = tmp_path / "b.db"
    shutil.copy(a, b)
    matcher = LicenseDetector(db_path=str(b))
    b.unlink()
    with pytest.raises(DatabaseNotReadyError):
        matcher.detect(license_id="MIT")
    assert not b.exists()


def test_get_default_db_path_is_public() -> None:
    from licenseid import get_default_db_path  # pylint: disable=import-outside-toplevel

    assert "get_default_db_path" in licenseid.__all__
    assert get_default_db_path.__module__ == "licenseid.datadir"


# A file cut by another program (``cp``, ``: >``, ``truncate``) while a block
# or a statement holds its connection. With ``PRAGMA mmap_size`` set, a read of
# a mapped page past the new end killed the process with SIGBUS (item 40).
_POSIX_CUT = "a signal death and cutting a file in place are POSIX behaviour"


def _cut_to(size: int) -> Callable[[Path], None]:
    def cut(path: Path) -> None:
        os.truncate(path, size)

    return cut


def _cut_and_extend(path: Path) -> None:
    size = path.stat().st_size
    os.truncate(path, 0)
    os.truncate(path, size)


def _rewrite_half(path: Path) -> None:
    data = path.read_bytes()
    path.write_bytes(data[: len(data) // 2])


def _replace(path: Path) -> None:
    other = path.with_name("other.db")
    shutil.copy(path, other)
    os.replace(other, path)


@posix_only  # _POSIX_CUT; os.replace of an open file also fails on Windows
@pytest.mark.parametrize(
    ("cut", "answers"),
    [
        (_cut_to(0), False),
        (_cut_to(1), False),
        (_cut_to(4096), False),
        (_cut_to(4096 + 1234), False),
        (_cut_and_extend, False),
        (_rewrite_half, False),
        (_replace, True),
    ],
    ids=["zero", "one_byte", "page", "mid_page", "extended", "half", "replaced"],
)
def test_file_cut_between_queries_of_a_block(
    tmp_path: Path, cut: Callable[[Path], None], answers: bool
) -> None:
    """Between two statements only a cut to 0 crashed (SQLite re-reads the
    size); the others pin the error. A replaced file keeps its old inode."""
    path = make_ready_file_db(tmp_path / "hold.db")
    code, out, err = run_after_cut(HOLD_PROBE, path, cut)
    assert code == 0, (code, err)
    if answers:
        assert out.strip() == "answered"
    else:
        assert out.startswith("DatabaseNotReadyError"), out


@posix_only  # _POSIX_CUT
@pytest.mark.parametrize("size", [0, 1, 4096, 5330, 20_000], ids=str)
@pytest.mark.parametrize("in_block", [True, False], ids=["block", "no_block"])
def test_file_cut_while_a_statement_runs(
    tmp_path: Path, size: int, in_block: bool
) -> None:
    """Every size crashed here, in a block or not: the cursor is half read."""
    path = make_ready_file_db(tmp_path / "scan.db")
    with writer(path) as conn:
        conn.executemany(
            "INSERT INTO db_metadata (key, value) VALUES (?, ?)",
            [(f"pad{i:03}", "x" * 4096) for i in range(64)],
        )
    probe = SCAN_PROBE.replace("IN_BLOCK", str(in_block))
    code, out, err = run_after_cut(probe, path, _cut_to(size))
    assert code == 0, (code, err)
    assert out.startswith("DatabaseNotReadyError"), out
