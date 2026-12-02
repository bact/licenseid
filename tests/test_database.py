# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Tests for LicenseDatabase._connection()'s close-on-exit guarantee."""
# pylint: disable=redefined-outer-name,missing-function-docstring,protected-access

import io
import sqlite3
import tarfile
import uuid
from collections.abc import Generator
from functools import partial
from pathlib import Path
from unittest import mock

import pytest
from click.testing import CliRunner
from conftest import GivenWarnings, assert_cached_tarball_removed, is_closed
from db_asserts import UPDATE_ACTION
from db_variants import create_database, make_ready_file_db, writer

from licenseid.cli import cli
from licenseid.database import LicenseDatabase
from licenseid.dbcheck import check_database_ready
from licenseid.dbschema import BUILD_VERSION, NORMALIZATION_VERSION
from licenseid.errors import DatabaseNotReadyError, LicenseIdError


@pytest.fixture()
def db(tmp_path: Path) -> Generator[LicenseDatabase, None, None]:
    db_path = str(tmp_path / f"test_{uuid.uuid4().hex[:8]}.db")
    create_database(Path(db_path))
    yield LicenseDatabase(db_path)


def test_connection_closes_after_successful_query(
    db: LicenseDatabase, opened: list[sqlite3.Connection]
) -> None:
    """A query method must close its connection, not just commit it."""
    db.get_metadata()

    assert opened and all(is_closed(conn) for conn in opened)


def test_connection_closes_even_when_the_query_raises(db: LicenseDatabase) -> None:
    """The connection must be closed on the exception path too, not leaked."""
    with pytest.raises(RuntimeError, match="boom"), db._connection() as conn:
        raise RuntimeError("boom")

    assert is_closed(conn)


def test_connection_commits_before_closing(db: LicenseDatabase) -> None:
    """Data written inside the context manager must survive past its exit."""
    with db._connection(write=True) as conn:
        conn.execute(
            "INSERT INTO db_metadata (key, value) VALUES (?, ?)",
            ("test_key", "test_value"),
        )

    with db._connection() as conn:
        row = conn.execute(
            "SELECT value FROM db_metadata WHERE key = ?", ("test_key",)
        ).fetchone()
    assert row == ("test_value",)


def _write_tarball(path: Path, truncate_to: int | None = None) -> None:
    payload = io.BytesIO()
    with tarfile.open(fileobj=payload, mode="w:gz") as tar:
        data = b"x" * 5000
        info = tarfile.TarInfo("root/json/licenses.json")
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))
    blob = payload.getvalue()
    path.write_bytes(blob if truncate_to is None else blob[:truncate_to])


@pytest.mark.parametrize(
    "corrupt",
    [b"not a tarball at all", None],
    ids=["not_gzip", "truncated_gzip"],
)
@pytest.mark.usefixtures("printed")  # update's lines, as the command prints them
def test_corrupt_cached_tarball_is_removed(
    db: LicenseDatabase,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    corrupt: bytes | None,
) -> None:
    """A corrupt/truncated cached tarball fails once with a clear message and
    is deleted so the next run re-downloads it instead of failing forever."""
    tar_path = tmp_path / "spdx-data-v9.99.tar.gz"
    if corrupt is None:
        _write_tarball(tar_path, truncate_to=60)
    else:
        tar_path.write_bytes(corrupt)

    assert_cached_tarball_removed(db, tar_path, capsys)


def test_a_corrupt_tarball_another_process_holds_is_not_called_removed(
    db: LicenseDatabase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Windows refuses to delete a file that is open elsewhere: the message
    must not say "removed" for a file that is still there."""
    tar_path = tmp_path / "spdx-data-v9.99.tar.gz"
    tar_path.write_bytes(b"not a tarball at all")

    def held(self: Path, missing_ok: bool = False) -> None:
        raise PermissionError(13, "in use")

    monkeypatch.setattr(Path, "unlink", held)
    with pytest.raises(LicenseIdError) as info:
        db.update_from_remote(version="9.99", source="upstream")
    assert str(info.value).startswith("spdx-data-v9.99.tar.gz: cache unusable: ")
    assert str(info.value).endswith("; remove it and run 'licenseid update' again")
    assert tar_path.exists()


CURRENT = {
    "normalization_version": NORMALIZATION_VERSION,
    "build_version": BUILD_VERSION,
}


def newer(rules: str, stamp: str, current: str) -> str:
    return f"WARNING: database: {rules} v{stamp} newer: current v{current}"


def outdated(rules: str, stamp: str, current: str) -> str:
    return f"database: {rules} v{stamp} outdated: current v{current}{UPDATE_ACTION}"


NEXT = str(int(BUILD_VERSION) + 1)  # the build after this one
NORM_OLD = outdated("normalization", "1", NORMALIZATION_VERSION)
BUILD_OLD = outdated("build", "1", BUILD_VERSION)


@pytest.mark.parametrize(
    ("stamps", "expected"),
    [
        (CURRENT, []),
        ({**CURRENT, "normalization_version": "1"}, NORM_OLD),
        ({**CURRENT, "build_version": "1"}, BUILD_OLD),
        ({}, NORM_OLD),  # a database from before either stamp
        ({"normalization_version": "1", "build_version": "1"}, NORM_OLD),
        # a later licenseid built it: newer, not outdated, and nothing to run
        (
            {**CURRENT, "build_version": NEXT},
            [newer("build", NEXT, BUILD_VERSION)],
        ),
        (
            {**CURRENT, "normalization_version": "10"},  # 10 > 2, not "10" < "2"
            [newer("normalization", "10", NORMALIZATION_VERSION)],
        ),
        ({**CURRENT, "build_version": f"0{BUILD_VERSION}"}, []),  # same number
        # a stamp that is no number: no licenseid wrote it, so it is older
        ({**CURRENT, "build_version": "x"}, outdated("build", "x", BUILD_VERSION)),
        (
            {**CURRENT, "build_version": "-3"},
            outdated("build", "-3", BUILD_VERSION),
        ),
        (
            {**CURRENT, "build_version": "\u0664"},  # an Arabic-Indic 4
            outdated("build", "\u0664", BUILD_VERSION),
        ),
        (
            {**CURRENT, "build_version": "9" * 5000},  # past int()'s digit limit
            outdated("build", "9" * 60 + "...", BUILD_VERSION),  # one_line
        ),
        ({"normalization_version": "1", "build_version": NEXT}, NORM_OLD),
    ],
    ids=[
        "current",
        "normalization",
        "build",
        "unstamped",
        "both",
        "newer-build",
        "newer-two-digits",
        "leading-zero",
        "letter",
        "negative",
        "non-ascii-digit",
        "huge",
        "older-and-newer",
    ],
)
def test_older_build_rules_are_not_ready_and_newer_warn(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    given: GivenWarnings,
    stamps: dict[str, str],
    expected: str | list[str],
) -> None:
    """An older stamp (a missing one, or one that is no number, counts as
    older) is not ready, normalisation first (*expected*: the refusal); a
    newer one warns (*expected*: the warnings)."""
    path = make_ready_file_db(tmp_path / "stamped.db")
    with writer(path) as conn:
        conn.execute(
            "DELETE FROM db_metadata"
            " WHERE key IN ('normalization_version', 'build_version')"
        )
        conn.executemany(
            "INSERT INTO db_metadata (key, value) VALUES (?, ?)", stamps.items()
        )
    before = path.read_bytes()
    warned = expected if isinstance(expected, list) else []
    if isinstance(expected, list):
        check_database_ready(str(path))
        LicenseDatabase(str(path), create=False)
    else:
        for opener in (check_database_ready, partial(LicenseDatabase, create=False)):
            with pytest.raises(DatabaseNotReadyError) as raised:
                opener(str(path))
            assert str(raised.value) == expected
    assert given.lines().splitlines() == warned
    assert capsys.readouterr() == ("", "")  # given, never printed
    assert path.read_bytes() == before

    # Opened to build, as update does: it is about to fix what it would say.
    LicenseDatabase(str(path))
    assert given.take() == []
    assert path.read_bytes() == before


def test_a_database_with_no_rows_is_empty_not_stamped(
    db: LicenseDatabase, capsys: pytest.CaptureFixture[str], given: GivenWarnings
) -> None:
    capsys.readouterr()
    with pytest.raises(DatabaseNotReadyError, match="^database: empty: "):
        LicenseDatabase(str(db.db_path), create=False)
    assert (capsys.readouterr().err, given.take()) == ("", [])


def test_update_does_not_warn_about_the_database_it_is_rebuilding(
    db: LicenseDatabase,
) -> None:
    with db._connection(write=True) as conn:
        conn.executemany(
            "INSERT OR REPLACE INTO db_metadata (key, value) VALUES (?, ?)",
            [("license_list_version", "9.99"), ("build_version", "1")],
        )
        conn.commit()
    with mock.patch.object(
        LicenseDatabase, "update_from_remote", autospec=True, return_value=True
    ) as update:
        result = CliRunner().invoke(cli, ["--db", str(db.db_path), "update"])
    assert result.exit_code == 0
    update.assert_called_once()
    assert "outdated" not in result.stderr
