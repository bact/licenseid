# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Which list ``resolve()`` reads when it has both a database at the
default path and a bundle in the wheel: the newer List wins; a tie goes
to the database only when this licenseid's rules built its rows.
``tests/test_option_matrix_resolve.py`` holds the axes; this file the edges."""
# pylint: disable=missing-function-docstring

import re
from pathlib import Path
from unittest import mock

import pytest
from conftest import GivenWarnings, said_by_default
from db_asserts import (  # noqa: F401  # pylint: disable=unused-import
    UPDATE_ACTION,
    safe_home,
)
from db_variants import create_database, make_ready_file_db, writer
from release_fakes import release_bundle, ship

from licenseid import LicenseDatabase, listsource, resolve
from licenseid.datadir import get_default_db_path
from licenseid.dbcheck import check_database_ready
from licenseid.dbschema import BUILD_VERSION
from licenseid.errors import DatabaseNotReadyError, InvalidInputError

DB_VERSION = "3.30"


def _default_db(version: str = DB_VERSION, build: str | None = None) -> Path:
    """A usable database at the default path, of List *version*, its rows
    stamped *build* (None: this licenseid's)."""
    path = Path(get_default_db_path())
    path.parent.mkdir(parents=True)
    make_ready_file_db(path)
    with writer(path) as conn:
        conn.execute(
            "UPDATE db_metadata SET value = ? WHERE key = 'license_list_version'",
            (version,),
        )
        if build is not None:
            conn.execute(
                "UPDATE db_metadata SET value = ? WHERE key = 'build_version'",
                (build,),
            )
    return path


def _read(value: str = "MIT") -> tuple[str, str | None]:
    lists = resolve(value)["lists"]
    assert len(lists) == 1  # only the list read is reported
    return lists[0]["source"], lists[0]["version"]


@pytest.mark.parametrize(
    ("bundle", "expected"),
    [
        ("3.29", ("database", DB_VERSION)),
        ("3.29.9", ("database", DB_VERSION)),
        ("3.31", ("packaged", "3.31")),
        ("3.30.1", ("packaged", "3.30.1")),
        ("4", ("packaged", "4")),
        ("3.30", ("database", DB_VERSION)),  # a tie
        ("3.30.0", ("database", DB_VERSION)),  # a tie in other words
        ("3.30rc1", ("database", DB_VERSION)),  # no number: never older
    ],
)
def test_the_newer_list_wins(
    monkeypatch: pytest.MonkeyPatch, bundle: str, expected: tuple[str, str]
) -> None:
    ship(monkeypatch, release_bundle(bundle))
    _default_db()
    assert _read() == expected


@pytest.mark.parametrize("version", ["next", "3.30-beta"])  # "" is not ready
def test_a_database_version_that_is_no_number_is_a_tie(
    monkeypatch: pytest.MonkeyPatch, version: str
) -> None:
    ship(monkeypatch, release_bundle("3.30"))
    _default_db(version)
    assert _read()[0] == "database"


FALLBACK = f"; using packaged data v{DB_VERSION}"


@pytest.mark.parametrize(
    ("build", "warning"),
    [
        ("1", f"build v1 outdated: current v{BUILD_VERSION}{FALLBACK}"),
        ("x", f"build vx outdated: current v{BUILD_VERSION}{FALLBACK}"),
        ("99", f"build v99 newer: current v{BUILD_VERSION}"),
    ],
)
def test_a_tie_goes_to_the_bundle_unless_the_build_is_current(
    monkeypatch: pytest.MonkeyPatch,
    given: GivenWarnings,
    build: str,
    warning: str,
) -> None:
    """An older build is not read (the bundle, after its refusal); a newer
    one warns as it opens, and the answer is the bundle's."""
    ship(monkeypatch, release_bundle(DB_VERSION))
    _default_db(build=build)
    assert _read() == ("packaged", DB_VERSION)
    assert given.lines() == f"WARNING: database: {warning}\n"


@pytest.mark.parametrize("build", ["1", "3"])
def test_an_older_build_is_not_read_whatever_its_list(
    monkeypatch: pytest.MonkeyPatch,
    build: str,
    given: GivenWarnings,
) -> None:
    ship(monkeypatch, release_bundle("3.29"))
    _default_db(build=build)
    assert _read() == ("packaged", "3.29")
    assert given.conditions() == {f"build v{build} outdated"}


def test_a_newer_list_of_a_newer_build_is_read(
    monkeypatch: pytest.MonkeyPatch, given: GivenWarnings
) -> None:
    ship(monkeypatch, release_bundle("3.29"))
    _default_db(build="99")
    assert _read() == ("database", DB_VERSION)
    assert given.conditions() == {"build v99 newer"}


@pytest.mark.parametrize("build", [f"0{BUILD_VERSION}", BUILD_VERSION])
def test_a_current_build_is_read_as_a_number(
    monkeypatch: pytest.MonkeyPatch, build: str
) -> None:
    ship(monkeypatch, release_bundle(DB_VERSION))
    _default_db(build=build)
    assert _read() == ("database", DB_VERSION)


def test_a_directory_at_the_default_path_warns(
    monkeypatch: pytest.MonkeyPatch, given: GivenWarnings
) -> None:
    """There, but not a database: unusable, so said, then the bundle."""
    ship(monkeypatch, release_bundle("9.99"))
    path = Path(get_default_db_path())
    path.mkdir(parents=True)
    assert _read() == ("packaged", "9.99")
    err = given.lines()
    assert err.startswith(f"WARNING: database: unreadable: {path}: ")
    assert err.endswith("; using packaged data v9.99\n")


def test_each_fallback_is_said_once(monkeypatch: pytest.MonkeyPatch) -> None:
    """A second condition is a second warning; a repeat is none."""
    ship(monkeypatch, release_bundle("9.99"))
    path = Path(get_default_db_path())
    path.parent.mkdir(parents=True)
    path.write_bytes(b"")
    said = [said_by_default(_read), said_by_default(_read)]
    with writer(path) as conn:
        conn.execute("CREATE TABLE notes (body TEXT)")
    said += [said_by_default(_read), said_by_default(_read)]
    assert said == [
        [f"database: empty: {path}; using packaged data v9.99"],
        [],
        [f"database: invalid: {path}; using packaged data v9.99"],
        [],
    ]


def test_a_fallback_is_said_at_every_call_to_a_filter_that_says_always(
    monkeypatch: pytest.MonkeyPatch, given: GivenWarnings
) -> None:
    """The choice is kept, and its warning with it: a caller whose filter
    asks for every warning gets it for every value."""
    ship(monkeypatch, release_bundle("9.99"))
    path = Path(get_default_db_path())
    path.parent.mkdir(parents=True)
    path.write_bytes(b"")
    _read()
    _read()
    _read()
    line = f"WARNING: database: empty: {path}; using packaged data v9.99\n"
    assert given.lines() == line * 3


def test_an_unusable_bundle_leaves_the_database_error(
    monkeypatch: pytest.MonkeyPatch, given: GivenWarnings
) -> None:
    ship(monkeypatch, b"not gzip")
    with pytest.raises(DatabaseNotReadyError, match="^database: not found: "):
        resolve("MIT")
    detail = "BadGzipFile: Not a gzipped file (b'no')"
    with pytest.raises(
        DatabaseNotReadyError,
        match=f"^{re.escape(f'spdx-bundle.json.gz: invalid: {detail}')}$",
    ) as raised:
        resolve("MIT", source="packaged")
    assert (raised.value.condition, raised.value.detail) == ("invalid", detail)
    # Each call that reads the shipped list gives its warning (filter always).
    line = f"WARNING: spdx-bundle.json.gz: invalid: {detail}\n"
    assert given.lines() == line * 2


def test_no_bundle_says_not_found() -> None:
    with pytest.raises(DatabaseNotReadyError) as raised:
        resolve("MIT", source="packaged")
    assert str(raised.value) == "spdx-bundle.json.gz: not found"
    assert (raised.value.condition, raised.value.detail) == ("not found", None)


@pytest.mark.parametrize("source", ["Auto", "db", "", None, 1])
def test_an_unknown_source_is_refused(source: object) -> None:
    message = f"option: invalid: source: {source!r}; pass auto, database or packaged"
    with pytest.raises(InvalidInputError, match=f"^{re.escape(message)}$"):
        resolve("MIT", source=source)  # type: ignore[arg-type]


def test_source_is_a_keyword() -> None:
    with pytest.raises(TypeError):
        # pylint: disable-next=too-many-function-args
        resolve("MIT", None, "packaged")  # type: ignore[call-arg]


def test_a_packaged_answer_reads_no_database(monkeypatch: pytest.MonkeyPatch) -> None:
    """source="packaged" never opens the default database."""
    ship(monkeypatch, release_bundle("9.99"))
    path = Path(get_default_db_path())
    path.parent.mkdir(parents=True)
    path.write_bytes(b"")
    assert _read_source("packaged") == ("packaged", "9.99")
    assert path.read_bytes() == b""


def _read_source(source: str) -> tuple[str, str | None]:
    lists = resolve("MIT", source=source)  # type: ignore[arg-type]
    return lists["lists"][0]["source"], lists["lists"][0]["version"]


def test_a_database_with_no_rows_is_refused_by_source_database() -> None:
    """What auto calls empty, source="database" refuses, rather than
    answering unresolved for every value as 0.6.0 did."""
    path = Path(get_default_db_path())
    path.parent.mkdir(parents=True)
    create_database(path)
    message = f"database: empty: {path}{UPDATE_ACTION}"
    with pytest.raises(DatabaseNotReadyError, match=f"^{re.escape(message)}$"):
        resolve("MIT", source="database")


def test_a_database_given_is_checked_ready() -> None:
    """A database the caller opened is checked as
    one ``resolve()`` opens is (it was read unchecked, so an empty one
    answered ``unresolved`` for MIT)."""
    path = Path(get_default_db_path())
    path.parent.mkdir(parents=True)
    create_database(path)
    message = f"database: empty: {path}{UPDATE_ACTION}"
    with pytest.raises(DatabaseNotReadyError, match=f"^{re.escape(message)}$"):
        resolve("MIT", LicenseDatabase(str(path)), source="database")


@pytest.mark.parametrize("form", ["handle", "str", "path"])
def test_a_database_given_is_checked_once_while_its_file_stays(
    tmp_path: Path, form: str
) -> None:
    """The readiness check costs more than a lookup, so a database given
    is checked once while its file keeps its stamp, and again when it
    changes: an emptied file is refused, not read."""
    path = make_ready_file_db(tmp_path / "given.db")
    db: LicenseDatabase | str | Path = path
    if form == "handle":
        db = LicenseDatabase(str(path), create=False)
    elif form == "str":
        db = str(path)
    checks = mock.create_autospec(
        check_database_ready, side_effect=check_database_ready
    )
    with mock.patch("licenseid.listsource.check_database_ready", checks):
        for _ in range(3):
            assert resolve("MIT", db)["expression"] == "MIT"
        assert checks.call_count == 1
        with writer(path) as conn:
            conn.execute("DELETE FROM licenses")
        with pytest.raises(DatabaseNotReadyError, match="^database: empty: "):
            resolve("MIT", db)
        assert checks.call_count == 2


def test_reset_choice_forgets_the_databases_given(tmp_path: Path) -> None:
    path = str(make_ready_file_db(tmp_path / "given.db"))
    checks = mock.create_autospec(
        check_database_ready, side_effect=check_database_ready
    )
    with mock.patch("licenseid.listsource.check_database_ready", checks):
        resolve("MIT", path)
        listsource.reset_choice()
        resolve("MIT", path)
    assert checks.call_count == 2
