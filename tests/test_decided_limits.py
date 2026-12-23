# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Limits of the database decided not to be fixed (roadmap items 10 and
75): each pinned as it is, so a change to it is seen."""

import contextlib
import os
import shutil
import sqlite3
from pathlib import Path

import pytest
from click.testing import CliRunner
from conftest import posix_only
from db_asserts import (  # noqa: F401  # pylint: disable=unused-import
    UPDATE_ACTION,
    safe_home,
)
from db_variants import crashed, writer
from list_entries import lic_entry
from packaged_list import database_of, synthetic_bundle

from licenseid import resolve
from licenseid.cli import cli
from licenseid.dbschema import BUILD_VERSION
from licenseid.detector import LicenseDetector
from licenseid.errors import DatabaseNotReadyError

BODY = (
    "permission is granted to use copy modify and share this work for any"
    " purpose provided that this notice appears in every copy of it"
)
OTHER = (
    "redistribution of this software in any form is allowed when the names"
    " of its authors are kept and no warranty of any kind is given for it"
)
RAW = synthetic_bundle(
    (lic_entry("MIT", "MIT License"), lic_entry("ISC", "ISC License")),
    {"MIT": BODY, "ISC": OTHER},
)


@pytest.fixture(name="fresh", scope="module")
def _fresh(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A database of this build, built once: tests copy it."""
    return database_of(RAW, tmp_path_factory.mktemp("fresh") / "licenses.db").db_path


def _copy(fresh: Path, tmp_path: Path) -> Path:
    path = tmp_path / "licenses.db"
    shutil.copyfile(fresh, path)
    return path


@posix_only
@pytest.mark.skipif(
    hasattr(os, "geteuid") and os.geteuid() == 0, reason="root writes anywhere"
)
def test_a_wal_database_on_read_only_media_is_unreadable(
    fresh: Path, tmp_path: Path
) -> None:
    """Item 10, decided: no ``immutable=1``. A file built before 0.4.2 (WAL
    mode) in a directory no one may write: SQLite's own words, no action,
    since ``update`` could not write there either."""
    path = _copy(fresh, tmp_path)
    with contextlib.closing(sqlite3.connect(path)) as conn:
        conn.execute("PRAGMA journal_mode = WAL")
    tmp_path.chmod(0o555)
    try:
        result = CliRunner().invoke(cli, [f"--db={path}", "detect", "--id", "MIT"])
    finally:
        tmp_path.chmod(0o755)
    assert result.exit_code == 2
    assert result.stderr.startswith(f"ERROR: database: unreadable: {path}")
    assert "run 'licenseid update'" not in result.stderr


def test_a_text_edited_by_hand_is_read_as_it_is(fresh: Path, tmp_path: Path) -> None:
    """Item 75, decided: a file edited by hand is outside the contract. The
    edited text is the one compared, and the coverage is still at most 1."""
    path = _copy(fresh, tmp_path)
    edited = BODY + " and in every work made from it by anyone at all"
    with writer(path) as conn:
        conn.execute(
            "UPDATE license_texts SET search_text = ? WHERE license_id = 'MIT'",
            (edited,),
        )
    found = LicenseDetector(str(path)).detect(edited)
    assert found[0]["expression"] == "MIT"
    assert found[0]["exact"]  # the whole input equals the edited text
    assert all(r["coverage"] is None or r["coverage"] <= 1 for r in found)


def _swap_blobs(path: Path) -> None:
    """Swap the postings of a gram only MIT holds with one only ISC holds:
    blobs of one length, which no structural check can tell apart."""
    with writer(path) as conn:
        rows = conn.execute("SELECT h, ids FROM text_postings ORDER BY h").fetchall()
        by_ids: dict[bytes, int] = {}
        for gram, ids in rows:
            by_ids.setdefault(bytes(ids), gram)
        singles = sorted((k, h) for k, h in by_ids.items() if len(k) == 2)
        (one, first), (_, second) = singles[0], singles[-1]
        conn.execute("UPDATE text_postings SET ids = ? WHERE h = ?", (one, second))
        conn.execute(
            "UPDATE text_postings SET ids = ? WHERE h = ?", (singles[-1][0], first)
        )


def test_swapped_postings_keep_the_answer(fresh: Path, tmp_path: Path) -> None:
    """Item 75, decided: the postings carry no content check; a swap only a
    deliberate edit makes keeps the top answer and raises nothing; it only
    adds a runner-up, the other text, that Tier 1 now finds."""
    path = _copy(fresh, tmp_path)

    def answers() -> list[list[str]]:
        detector = LicenseDetector(str(path))
        return [[r["expression"] for r in detector.detect(t)] for t in (BODY, OTHER)]

    assert answers() == [["MIT"], ["ISC"]]
    _swap_blobs(path)
    assert answers() == [["MIT", "ISC"], ["ISC", "MIT"]]


def _outdated_and_crashed(fresh: Path, tmp_path: Path) -> Path:
    """An outdated file (build v7) that a writer left with a hot journal."""
    path = _copy(fresh, tmp_path)
    with writer(path) as conn:
        conn.execute("UPDATE db_metadata SET value = '7' WHERE key = 'build_version'")
    crashed(path, "DELETE FROM licenses")
    assert path.with_name(path.name + "-journal").exists()
    return path


def test_an_outdated_file_with_a_hot_journal_is_judged_after_its_rollback(
    fresh: Path, tmp_path: Path
) -> None:
    """Item 75, decided: the handle judges the file it rolled back, not the
    copy judged before: ``build vN outdated``, and ``update`` rebuilds it.
    ``check_database_ready`` cannot read past the journal, so the handle
    ``judged_database`` opens judges it once rolled back: it answered from
    the outdated file before."""
    path = _outdated_and_crashed(fresh, tmp_path)
    with pytest.raises(DatabaseNotReadyError) as raised:
        LicenseDetector(str(path)).detect(license_id="MIT")
    assert str(raised.value) == (
        f"database: build v7 outdated: current v{BUILD_VERSION}{UPDATE_ACTION}"
    )
    assert not path.with_name(path.name + "-journal").exists()  # rolled back
    database_of(RAW, path)
    assert LicenseDetector(str(path)).detect(license_id="MIT")


def test_resolve_with_the_database_refuses_it(fresh: Path, tmp_path: Path) -> None:
    """``resolve(value, db=path)`` answered from the outdated file before."""
    path = _outdated_and_crashed(fresh, tmp_path)
    with pytest.raises(DatabaseNotReadyError, match="build v7 outdated"):
        resolve("MIT", db=str(path))


@pytest.mark.parametrize("command", ["detect", "resolve", "is-osi"])
def test_the_cli_refuses_an_outdated_file_with_a_hot_journal(
    fresh: Path, tmp_path: Path, command: str
) -> None:
    """Exit 2 with the outdated build, not an answer."""
    path = _outdated_and_crashed(fresh, tmp_path)
    args = ["--id", "MIT"] if command == "detect" else ["MIT"]
    result = CliRunner().invoke(cli, [f"--db={path}", command, *args])
    assert result.exit_code == 2
    assert result.stderr.startswith("ERROR: database: build v7 outdated:")
