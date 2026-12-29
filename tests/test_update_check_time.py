# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""When an ``update`` with nothing to install stores that it checked: the
warning ``database: N days old`` asks for that ``update``."""
# pylint: disable=missing-function-docstring,protected-access

import contextlib
import os
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from release_fakes import (
    bundle_url,
    db_version,
    online,
    open_db,
    release_bundle,
    serve,
    ship,
    tarball_url,
    warnings_of,
    without,
)

from licenseid.cliinput import check_db_staleness
from licenseid.database import LicenseDatabase

pytestmark = pytest.mark.usefixtures("printed")

KEY = "last_check_datetime"


def _ago(**spans: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(**spans)).isoformat()


def _metadata(db: LicenseDatabase) -> dict[str, object]:
    return dict(db.get_metadata())


def _set_check(db: LicenseDatabase, value: str | None) -> None:
    with db._connection(write=True) as conn:
        conn.execute("DELETE FROM db_metadata WHERE key = ?", (KEY,))
        if value is not None:
            conn.execute("INSERT INTO db_metadata VALUES (?, ?)", (KEY, value))


def _installed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, checked: str | None
) -> LicenseDatabase:
    """A database at the latest list, 9.99, last checked at *checked*."""
    db = open_db(tmp_path)
    serve(monkeypatch, online())
    assert db.update_from_remote()
    _set_check(db, checked)
    return db


@pytest.mark.parametrize("use_cache", [False, True], ids=["remote", "cache"])
@pytest.mark.parametrize("days", [183, 2])
def test_a_check_that_finds_no_newer_list_is_stored(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    use_cache: bool,
    days: int,
) -> None:
    db = _installed(tmp_path, monkeypatch, _ago(days=days))
    before = _metadata(db)
    assert not db.update_from_remote(use_cache=use_cache)
    after = _metadata(db)
    assert str(after[KEY]) > _ago(minutes=5)
    # The rows are as they were: no kept reading of them is dropped.
    assert {**after, KEY: ""} == {**before, KEY: ""}
    capsys.readouterr()
    check_db_staleness(db)
    assert capsys.readouterr().err == ""


def test_a_missing_check_time_is_stored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = _installed(tmp_path, monkeypatch, None)
    assert not db.update_from_remote()
    assert str(_metadata(db)[KEY]) > _ago(minutes=5)


def test_a_check_within_a_day_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    checked = _ago(hours=23)
    db = _installed(tmp_path, monkeypatch, checked)
    assert not db.update_from_remote()
    assert _metadata(db)[KEY] == checked


@pytest.mark.parametrize(
    "case", ["given", "packaged", "offline", "no data", "stale cache", "newer build"]
)
def test_an_update_that_learns_of_no_latest_list_is_no_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str
) -> None:
    checked = _ago(days=200)
    db = _installed(tmp_path, monkeypatch, checked)
    ship(monkeypatch, release_bundle("9.99"))
    if case == "given":
        assert not db.update_from_remote(version="9.99")
    elif case == "packaged":
        assert not db.update_from_remote(source="packaged")
    elif case == "offline":
        serve(monkeypatch, {})
        assert not db.update_from_remote(use_cache=False)
    elif case == "no data":  # 10.0 is out, and cannot be had
        serve(
            monkeypatch,
            without(online("10.0"), bundle_url("10.0"), tarball_url("10.0")),
        )
        assert not db.update_from_remote(use_cache=False)
    elif case == "stale cache":
        serve(monkeypatch, {})
        old = time.time() - 400 * 86400
        for name in ("latest.json", "licenses.json"):
            if (path := db.db_path.parent / name).exists():
                os.utime(path, (old, old))
        assert not db.update_from_remote()
    else:
        with db._connection(write=True) as conn:
            conn.execute(
                "UPDATE db_metadata SET value = 999 WHERE key = 'build_version'"
            )
        assert not db.update_from_remote()
    assert db_version(db) == "9.99"
    assert _metadata(db)[KEY] == checked


def test_a_locked_database_is_a_warning_for_a_reading_handle_too(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = _installed(tmp_path, monkeypatch, _ago(days=200)).db_path
    db = LicenseDatabase(path, create=False)
    connect = sqlite3.connect
    monkeypatch.setattr(
        sqlite3, "connect", lambda *a, **k: connect(*a, **{**k, "timeout": 0})
    )
    with contextlib.closing(connect(path)) as other:
        other.execute("BEGIN IMMEDIATE")
        capsys.readouterr()
        assert not db.update_from_remote()
    (line,) = warnings_of(capsys.readouterr().err)
    assert line.startswith("WARNING: database: write failed: OperationalError: ")


def test_a_check_that_cannot_be_stored_is_a_warning(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    checked = _ago(days=200)
    db = _installed(tmp_path, monkeypatch, checked)
    with sqlite3.connect(db.db_path) as conn:
        conn.execute(
            "CREATE TRIGGER no_write BEFORE INSERT ON db_metadata"
            " BEGIN SELECT RAISE(ABORT, 'disk full'); END"
        )
    conn.close()
    capsys.readouterr()
    assert not db.update_from_remote()
    assert warnings_of(capsys.readouterr().err) == [
        "WARNING: database: write failed: IntegrityError: disk full"
    ]
    assert _metadata(db)[KEY] == checked
