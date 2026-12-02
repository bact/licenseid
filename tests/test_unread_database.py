# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A database file that a read-only connection cannot read is still judged.

The SQLite of macOS (3.51.0) opens no write-ahead-log file read-only when
its ``-wal`` is not beside it (a plain ``cp``), and no SQLite reads past a
hot journal. The verdict was then left open, and ``update`` and
``clear-cache`` took the open verdict for licenseid's own file: they wrote
licenseid's tables into another program's database, and deleted it. The file
is now judged as its bytes lie on disk (``dbcheck._stored_condition``), and,
where a journal or a log beside it holds more, on a copy that SQLite
recovers in a temporary directory: rolling back the file itself writes it.

Each state is built for real, so the tests hold on a SQLite that reads the
lone file too; ``blocked`` makes every read-only open fail, as macOS's does,
on any SQLite.
"""

# pylint: disable=missing-function-docstring,redefined-outer-name

import contextlib
import shutil
import sqlite3
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from db_asserts import (  # noqa: F401  # pylint: disable=unused-import
    run_cli,
    safe_home,  # an autouse fixture: imported to apply it here
)
from db_variants import create_database, make_ready_file_db, writer
from release_fakes import release_bundle, ship

from licenseid import dbcheck
from licenseid.database import LicenseDatabase
from licenseid.dbcheck import (
    _open_condition,
    check_database_ready,
    open_uri,
    reject_foreign_database,
)
from licenseid.errors import DatabaseNotReadyError

# The header of a rollback journal: SQLite takes the file for a hot one.
JOURNAL = b"\xd9\xd5\x05\xf9\x20\xa1\x63\xd7" + b"\x00" * 504


def lone_wal(path: Path) -> Path:
    """Put the database at *path* in WAL mode and leave it alone, without
    ``-wal`` and ``-shm``: what ``cp`` takes of one."""
    with contextlib.closing(sqlite3.connect(path)) as conn:
        assert conn.execute("PRAGMA journal_mode = WAL").fetchone() == ("wal",)
    for suffix in ("-wal", "-shm"):  # macOS's SQLite keeps them after a close
        path.with_name(path.name + suffix).unlink(missing_ok=True)
    assert path.read_bytes()[18:20] == b"\x02\x02"
    return path


def hot_journal(path: Path) -> Path:
    path.with_name(path.name + "-journal").write_bytes(JOURNAL)
    return path


def crashed(path: Path, *statements: str) -> Path:
    """*path* after a writer crashed between writing its pages to the file
    and deleting its journal: SQLite's own hot journal of a real
    transaction, which holds the pages as they were before it."""
    journal = path.with_name(path.name + "-journal")
    with contextlib.closing(sqlite3.connect(path, isolation_level=None)) as conn:
        conn.execute("PRAGMA synchronous = OFF")  # the pages reach the file now
        conn.execute("BEGIN IMMEDIATE")
        for statement in statements:
            conn.execute(statement)
        kept = journal.read_bytes()
        conn.execute("COMMIT")
    journal.write_bytes(kept)
    return path


def torn(path: Path) -> Path:
    """Page 1 of *path* half written: zeros after its 100-byte header."""
    data = bytearray(path.read_bytes())
    data[100:4096] = bytes(3996)
    path.write_bytes(bytes(data))
    return path


def logged(path: Path) -> Path:
    """Another program's WAL file whose tables are all in its ``-wal``,
    without ``-shm``: what a crash, or ``cp`` of both, leaves."""
    wal = path.with_name(path.name + "-wal")
    with contextlib.closing(sqlite3.connect(path)) as conn:
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA wal_autocheckpoint = 0")
        conn.execute("CREATE TABLE notes (body TEXT)")
        conn.commit()
        main, log = path.read_bytes(), wal.read_bytes()
    path.write_bytes(main)  # the close moved the log into the file: undone
    wal.write_bytes(log)
    path.with_name(path.name + "-shm").unlink(missing_ok=True)
    return path


def foreign(path: Path) -> Path:
    """Another program's database: one table, one row."""
    with writer(path) as conn:
        conn.execute("CREATE TABLE notes (body TEXT)")
        conn.execute("INSERT INTO notes VALUES ('not a licence')")
    return path


def block_readonly(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Make every read-only open fail from here on, as macOS's SQLite fails
    for a lone WAL file, until a connection opens for writing; the list
    holds the name of each one that did. A read of the file as stored
    (``immutable=1``) goes through."""
    real = sqlite3.connect
    writes: list[str] = []

    def connect(database: str | Path, *args: Any, **kwargs: Any) -> sqlite3.Connection:
        if "mode=ro" not in str(database):
            writes.append(str(database))
        elif "immutable=1" not in str(database) and not writes:
            raise sqlite3.OperationalError("unable to open database file")
        conn: sqlite3.Connection = real(database, *args, **kwargs)
        return conn

    monkeypatch.setattr(sqlite3, "connect", connect)
    return writes


def _blocked(path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    block_readonly(monkeypatch)
    return path


_INSERT = "INSERT INTO notes VALUES (1)"
_INDEXED = (_INSERT, "CREATE INDEX notes_body ON notes (body)")

# Another program's file in each state no read-only connection reads.
FOREIGN: dict[str, Callable[[Path, pytest.MonkeyPatch], Path]] = {
    "lone-wal": lambda path, _: lone_wal(foreign(path)),
    "hot-journal": lambda path, _: hot_journal(foreign(path)),
    "blocked": lambda path, patch: _blocked(foreign(path), patch),
    # Only the journal holds its tables; the file as stored has none.
    "dropped": lambda path, _: crashed(foreign(path), "DROP TABLE notes"),
    # Page 1 torn; in the journal when the transaction changed it, so a
    # recovery restores it. An INSERT alone leaves it to the commit (its
    # change counter), after the journal was taken: then no recovery
    # restores it, and the file cannot be judged.
    "restored": lambda path, _: torn(crashed(foreign(path), *_INDEXED)),
    # Its first table, not yet committed: the journal would empty the file.
    "created": lambda path, _: crashed(path, "CREATE TABLE notes (body)", _INSERT),
    "torn": lambda path, _: torn(crashed(foreign(path), _INSERT)),
    "logged": lambda path, _: logged(path),
    "logged-blocked": lambda path, patch: _blocked(logged(path), patch),
}


def _update(*args: str) -> Callable[[Path], int]:
    return lambda path: (
        run_cli(
            str(path), ["update", "--source", "packaged", "--no-cache", *args]
        ).exit_code
    )


def _api(call: Callable[[Path], object]) -> Callable[[Path], int]:
    def refused(path: Path) -> int:
        with pytest.raises(DatabaseNotReadyError):
            call(path)
        return 2

    return refused


# Everything that writes or deletes, and the lookups: each refuses (2).
ENTRIES: dict[str, Callable[[Path], int]] = {
    "update": _update(),
    "update --force": _update("--force"),
    "clear-cache": lambda path: run_cli(str(path), ["clear-cache"]).exit_code,
    "detect": lambda path: run_cli(str(path), ["detect", "--text", "MIT"]).exit_code,
    "LicenseDatabase": _api(lambda path: LicenseDatabase(str(path))),
    "create=False": _api(lambda path: LicenseDatabase(str(path), create=False)),
    "clear_cache": _api(LicenseDatabase.clear_cache),
    "update_from_remote": _api(
        lambda path: LicenseDatabase(str(path)).update_from_remote(source="packaged")
    ),
}


def _kept(path: Path) -> dict[str, bytes]:
    """The file and every file beside it of its name (``-journal``,
    ``-wal``): what no command may change, remove or add. Not ``-shm``, nor
    an empty ``-wal``: a reader of a WAL file makes them (an index, and a
    log of nothing), as upstream SQLite does for a lone one."""
    files = {
        name.name: name.read_bytes()
        for name in path.parent.iterdir()
        if name.name.startswith(path.name) and not name.name.endswith("-shm")
    }
    return {name: data for name, data in files.items() if data or name[-4:] != "-wal"}


def scratch(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[str]:
    """Make every temporary directory under *tmp_path*/``scratch``; the list
    holds each one made."""
    (tmp_path / "scratch").mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "scratch"))
    made: list[str] = []
    real = tempfile.mkdtemp

    def mkdtemp(*args: Any, **kwargs: Any) -> str:
        made.append(real(*args, **kwargs))
        return made[-1]

    monkeypatch.setattr(tempfile, "mkdtemp", mkdtemp)
    return made


@pytest.mark.parametrize("entry", sorted(ENTRIES))
@pytest.mark.parametrize("state", sorted(FOREIGN))
def test_another_programs_file_is_never_written_or_deleted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, state: str, entry: str
) -> None:
    ship(monkeypatch, release_bundle())
    path = FOREIGN[state](tmp_path / "notes.db", monkeypatch)
    made = scratch(monkeypatch, tmp_path)
    before = _kept(path)
    assert ENTRIES[entry](path) == 2
    assert _kept(path) == before
    assert not list((tmp_path / "scratch").iterdir())  # each copy is removed
    # Only a file a read-only connection cannot read past a journal or a log
    # beside it is judged on a copy.
    copied = ("dropped", "hot-journal", "logged-blocked", "restored", "torn")
    assert not made or state in copied


@pytest.mark.parametrize("state", sorted(FOREIGN))
@pytest.mark.parametrize("command", ["update", "clear-cache"])
def test_the_commands_call_it_invalid(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, state: str, command: str
) -> None:
    """Not ``unreadable``: no action licenseid could offer fits the file. A
    file no recovery can make readable is in doubt: SQLite's reason."""
    path = FOREIGN[state](tmp_path / "notes.db", monkeypatch)
    result = run_cli(str(path), [command])
    assert (result.exit_code, result.stdout) == (2, "")
    condition = "unreadable" if state == "torn" else "invalid"
    assert result.stderr.startswith(f"ERROR: database: {condition}: {path}")
    assert result.stderr.endswith(
        ": database disk image is malformed\n" if state == "torn" else f"{path}\n"
    )


def test_no_connection_for_writing_opens_another_programs_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Neither to judge it nor to heal it: a journal there stays its owner's."""
    path = foreign(tmp_path / "notes.db")
    writes = block_readonly(monkeypatch)
    for call in (
        lambda: reject_foreign_database(str(path)),
        lambda: LicenseDatabase(str(path)),
        lambda: LicenseDatabase(str(path), create=False),
    ):
        with pytest.raises(DatabaseNotReadyError):
            call()
    assert not writes


def test_a_lookup_leaves_another_programs_journal(tmp_path: Path) -> None:
    path = hot_journal(foreign(tmp_path / "notes.db"))
    with pytest.raises(DatabaseNotReadyError, match="^database: invalid: "):
        LicenseDatabase(str(path), create=False)
    assert path.with_name(path.name + "-journal").read_bytes() == JOURNAL


# What the stored bytes may decide (dbcheck._open_condition)


def _tag(path: Path) -> str | None:
    refusal = _open_condition(str(path))
    return refusal[0] if refusal else None


def test_a_file_that_cannot_be_opened_gets_the_verdict_of_its_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ours = create_database(tmp_path / "ours.db")
    ready = make_ready_file_db(tmp_path / "ready.db")
    other = foreign(tmp_path / "notes.db")
    damaged = tmp_path / "damaged.db"
    damaged.write_bytes(ready.read_bytes()[:100] + b"\xff" * 8092)
    block_readonly(monkeypatch)
    assert _tag(other) == "invalid"
    assert _tag(ours) == "empty"
    # Nothing to refuse in the bytes: the failed open is what there is to say.
    assert _tag(ready) == "unreadable"
    assert _tag(damaged) == "unreadable"


def test_a_journal_leaves_open_all_but_invalid(tmp_path: Path) -> None:
    """The journal may hold the rows the file lacks: only another program's
    tables are certain without it."""
    ours = hot_journal(create_database(tmp_path / "ours.db"))
    assert _tag(ours) is None
    assert _tag(hot_journal(foreign(tmp_path / "notes.db"))) == "invalid"
    check_database_ready(str(ours))  # no verdict: the handle rolls it back


def test_a_locked_file_is_not_read_as_stored(tmp_path: Path) -> None:
    """Somebody is writing it: its bytes are half of the story."""
    path = foreign(tmp_path / "notes.db")
    with contextlib.closing(sqlite3.connect(path)) as holder:
        holder.execute("PRAGMA locking_mode = EXCLUSIVE")
        holder.execute("BEGIN EXCLUSIVE")
        holder.execute("INSERT INTO notes VALUES ('more')")
        assert _tag(path) == "unknown"
        holder.rollback()


# licenseid's own file in those states is still what the commands repair

OWN: dict[str, Callable[[Path], Path]] = {
    "blocked": Path,
    "crashed": lambda path: crashed(path, "DELETE FROM licenses"),
    "hot-journal": hot_journal,
    "lone-wal": lone_wal,
}


@pytest.mark.parametrize("state", sorted(OWN))
def test_update_still_builds_licenseids_own_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, state: str
) -> None:
    ship(monkeypatch, release_bundle())
    path = make_ready_file_db(tmp_path / "licenses.db")
    with writer(path) as conn:  # of an older build: update builds it again
        conn.execute("UPDATE db_metadata SET value = '1' WHERE key = 'build_version'")
    path = OWN[state](path)
    with monkeypatch.context() as patch:
        if state == "blocked":
            block_readonly(patch)
        result = run_cli(str(path), ["update", "--source", "packaged", "--no-cache"])
    assert (result.exit_code, "STATUS=updated" in result.stdout) == (0, True)
    check_database_ready(str(path))
    assert path.read_bytes()[18:20] == b"\x01\x01"  # out of WAL mode


@pytest.mark.parametrize("state", sorted(OWN))
def test_clear_cache_still_deletes_licenseids_own_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, state: str
) -> None:
    path = make_ready_file_db(tmp_path / "licenses.db")
    path = OWN[state](path)
    if state == "blocked":
        block_readonly(monkeypatch)
    result = run_cli(str(path), ["clear-cache"])
    assert (result.exit_code, "STATUS=cleared" in result.stdout) == (0, True)
    assert not path.exists()


def _malformed(path: Path) -> Path:
    """licenseid's file with every page after the header overwritten."""
    path.write_bytes(path.read_bytes()[:100] + b"\xff" * 8092)
    return path


# A file beside the database that SQLite replays nothing from.
IDLE: dict[str, tuple[str, bytes]] = {
    "empty-wal": ("-wal", b""),  # macOS's SQLite leaves one at each close
    "empty-journal": ("-journal", b""),
    "ended-journal": ("-journal", bytes(512)),  # its header zeroed at commit
}


@pytest.mark.parametrize("idle", sorted(IDLE))
@pytest.mark.parametrize("command", ["update", "clear-cache"])
def test_a_side_file_with_nothing_to_replay_is_no_doubt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, idle: str, command: str
) -> None:
    """A malformed file of licenseid's own is what ``clear-cache`` removes:
    an empty log or a finished journal beside it holds nothing to recover,
    so no copy is made and nothing is left in doubt (exit 2)."""
    ship(monkeypatch, release_bundle())
    path = _malformed(make_ready_file_db(tmp_path / "licenses.db"))
    suffix, data = IDLE[idle]
    path.with_name(path.name + suffix).write_bytes(data)
    made = scratch(monkeypatch, tmp_path)
    assert _tag(path) == "unreadable"
    args = ["update", "--source", "packaged", "--no-cache"]
    result = run_cli(str(path), args if command == "update" else [command])
    assert not made
    if command == "update":  # as before: only ``clear-cache`` mends this one
        assert result.exit_code == 1
        assert result.stderr.startswith("ERROR: database: update failed: ")
    else:
        assert (result.exit_code, path.exists()) == (0, False)


@pytest.mark.parametrize("idle", sorted(IDLE))
def test_another_programs_file_beside_an_idle_side_file_is_invalid(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, idle: str
) -> None:
    path = foreign(tmp_path / "notes.db")
    suffix, data = IDLE[idle]
    path.with_name(path.name + suffix).write_bytes(data)
    made = scratch(monkeypatch, tmp_path)
    block_readonly(monkeypatch)
    before = _kept(path)
    assert _tag(path) == "invalid"
    assert run_cli(str(path), ["clear-cache"]).exit_code == 2
    assert _kept(path) == before
    assert not made


def test_a_copy_that_cannot_be_made_says_so(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A full disk is no fault of the file: the line names the copy."""
    path = crashed(make_ready_file_db(tmp_path / "licenses.db"), "DELETE FROM licenses")
    before = _kept(path)
    scratch(monkeypatch, tmp_path)

    def full(*_: object) -> None:
        raise OSError(28, "No space left on device", "copy.db")

    monkeypatch.setattr(shutil, "copyfile", full)
    assert _tag(path) == "unknown"
    result = run_cli(str(path), ["clear-cache"])
    assert (result.exit_code, result.stdout) == (2, "")
    assert result.stderr == (
        f"ERROR: database: unreadable: {path}: "
        "needs recovery: copy failed: No space left on device\n"
    )
    assert _kept(path) == before
    assert not list((tmp_path / "scratch").iterdir())


def test_a_failed_read_is_not_a_file_without_tables(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Opening the handle made the tables a newer licenseid's file lacks,
    whenever its first read failed: now it reads again before it writes."""
    path = make_ready_file_db(tmp_path / "licenses.db")
    with writer(path) as conn:
        conn.execute("UPDATE db_metadata SET value = '99' WHERE key = 'build_version'")
        conn.execute("DROP INDEX idx_licenses_name")
    before = path.read_bytes()
    writes = block_readonly(monkeypatch)
    LicenseDatabase(str(path))
    assert writes, "the handle did not open for writing to read again"
    assert path.read_bytes() == before


def test_a_lookup_still_recovers_licenseids_own_file(tmp_path: Path) -> None:
    """Judged on a copy, then rolled back for real: the row is back."""
    path = crashed(make_ready_file_db(tmp_path / "licenses.db"), "DELETE FROM licenses")
    assert LicenseDatabase(str(path), create=False).get_license_details("MIT")
    assert not path.with_name(path.name + "-journal").exists()


def test_a_ready_file_is_never_copied(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = make_ready_file_db(tmp_path / "licenses.db")
    made = scratch(monkeypatch, tmp_path)
    check_database_ready(str(path))
    assert LicenseDatabase(str(path), create=False).get_license_details("MIT")
    assert run_cli(str(path), ["detect", "--text", "MIT"]).exit_code == 0
    assert not made


def test_a_copy_above_the_bound_is_not_made(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Over the bound the file is in doubt: a lookup goes on and is refused
    before it rolls anything back; ``update`` and ``clear-cache`` refuse."""
    assert dbcheck.COPY_LIMIT == 134217728  # bytes: a real database is ~18 MB
    path = crashed(make_ready_file_db(tmp_path / "licenses.db"), "DELETE FROM licenses")
    size = path.stat().st_size + path.with_name(path.name + "-journal").stat().st_size
    made = scratch(monkeypatch, tmp_path)
    monkeypatch.setattr(dbcheck, "COPY_LIMIT", size)
    assert _tag(path) is None
    monkeypatch.setattr(dbcheck, "COPY_LIMIT", size - 1)
    assert _tag(path) == "unknown"
    before = _kept(path)
    for command in (["clear-cache"], ["update", "--source", "packaged"]):
        result = run_cli(str(path), command)
        assert result.exit_code == 2
        assert result.stderr == (
            f"ERROR: database: unreadable: {path}: "
            f"needs recovery: {size} bytes to copy, over {size - 1}\n"
        )
    with pytest.raises(DatabaseNotReadyError, match="needs recovery"):
        LicenseDatabase(str(path), create=False)
    assert _kept(path) == before
    assert len(made) == 1  # only the copy within the bound


def test_a_journal_that_names_a_super_journal_is_not_copied(tmp_path: Path) -> None:
    """Rolling back a copy of such a journal may read, or delete, the super
    journal: a file of another program's transaction over several files.
    Made up: the record SQLite ends such a journal with (licenseid never
    attaches a second file, so its own journal never has one)."""
    path = crashed(foreign(tmp_path / "notes.db"), "DROP TABLE notes")
    journal = path.with_name(path.name + "-journal")
    name = str(tmp_path / "notes.db-mj01").encode()
    tail = len(name).to_bytes(4, "big") + sum(name).to_bytes(4, "big")
    journal.write_bytes(journal.read_bytes() + name + tail + JOURNAL[:8])
    before = _kept(path)
    assert _tag(path) == "unknown"
    assert _kept(path) == before


def test_the_stored_read_drops_the_callers_immutable() -> None:
    """SQLite takes the first ``immutable`` of a URI: the caller's ``0``
    would have read the file through its journal and log."""
    uri = open_uri("file:/x/notes.db?immutable=0&cache=shared", immutable=True)
    assert uri == "file:/x/notes.db?cache=shared&mode=ro&immutable=1"
    assert open_uri("/x/notes.db", immutable=True).endswith("?mode=ro&immutable=1")


def test_a_uri_with_immutable_0_is_judged_as_stored(tmp_path: Path) -> None:
    """Only macOS's SQLite fails the read-only open of this file; another
    SQLite reads it there, and the test passes either way."""
    path = lone_wal(foreign(tmp_path / "notes.db"))
    with pytest.raises(DatabaseNotReadyError, match="^database: invalid: "):
        LicenseDatabase.clear_cache(f"file:{path}?immutable=0")
    assert path.exists()
