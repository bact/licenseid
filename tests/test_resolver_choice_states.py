# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""What ``resolve()`` reads, and says, for every state of the database at
the default path, on a first call and on a repeat (characterisation of the
list choice, before it is kept per file stamp)."""
# pylint: disable=missing-function-docstring

import pytest
from conftest import GivenWarnings, said_by_default
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from release_fakes import release_bundle, ship
from resolve_states import (
    EMPTY,
    INVALID,
    MISSING,
    NEWER_BUILD,
    NEWER_BUILD_WARNING,
    NO_HOME,
    NO_ROWS,
    OUTDATED,
    UNREADABLE,
    USABLE,
    build,
)

from licenseid import resolve
from licenseid.datadir import get_default_db_path
from licenseid.dbschema import BUILD_VERSION
from licenseid.errors import DatabaseNotReadyError

# The database is List 3.30; a bundle of 9.99 is newer, one of 3.29 older.
NEWER, OLDER = "9.99", "3.29"
# A database of an older build is not read, whatever the bundle's version.
OUTDATED_REFUSAL = f"database: build v1 outdated: current v{BUILD_VERSION}"
# state, bundle: the source read, and the warning said by the first call
# ({path} is the default path); a repeat says nothing and reads the same.
CASES = [
    (USABLE, NEWER, "packaged", ""),
    (USABLE, OLDER, "database", ""),
    (OUTDATED, NEWER, "packaged", OUTDATED_REFUSAL),
    (OUTDATED, OLDER, "packaged", OUTDATED_REFUSAL),
    (NEWER_BUILD, NEWER, "packaged", NEWER_BUILD_WARNING),
    (NEWER_BUILD, OLDER, "database", NEWER_BUILD_WARNING),
    (MISSING, NEWER, "packaged", ""),
    (NO_HOME, NEWER, "packaged", ""),
    (INVALID, NEWER, "packaged", "database: invalid: {path}"),
    (EMPTY, NEWER, "packaged", "database: empty: {path}"),
    (NO_ROWS, NEWER, "packaged", "database: empty: {path}"),
]


def _warnings(err: str, path: str) -> str:
    return err.replace(path, "{path}")


@pytest.mark.parametrize("case", CASES, ids=[f"{c[0]}-{c[1]}" for c in CASES])
def test_auto_reads_and_says(
    monkeypatch: pytest.MonkeyPatch,
    given: GivenWarnings,
    case: tuple[str, str, str, str],
) -> None:
    # Each of the three calls says it: the fixture's filter is "always".
    state, bundle, source, warning = case
    ship(monkeypatch, release_bundle(bundle))
    build(state, monkeypatch)
    for _ in range(3):
        assert resolve("MIT")["lists"][0]["source"] == source
    err = given.lines()
    if warning.startswith("database:"):
        warning = f"WARNING: {warning}; using packaged data v{bundle}\n"
    if state == NO_HOME:
        assert err == ""
    else:
        assert _warnings(err, str(get_default_db_path())) == warning * 3
    assert said_by_default(lambda: resolve("MIT")) == []  # by default: once


def test_auto_reads_a_directory_and_says(
    monkeypatch: pytest.MonkeyPatch, given: GivenWarnings
) -> None:
    """A choice that is not kept (``unreadable``) is made, and said, by each
    call to a filter that says ``always``; by default once per process."""
    ship(monkeypatch, release_bundle(NEWER))
    build(UNREADABLE, monkeypatch)
    for _ in range(3):
        assert resolve("MIT")["lists"][0]["source"] == "packaged"
    err = given.lines()
    assert err.count("WARNING: database: unreadable: ") == 3
    assert err.endswith(f"; using packaged data v{NEWER}\n")
    assert said_by_default(lambda: resolve("MIT")) == []


@pytest.mark.parametrize(
    ("state", "condition"),
    [
        (MISSING, "not found"),
        (INVALID, "invalid"),
        (EMPTY, "empty"),
        (NO_ROWS, "empty"),
        (UNREADABLE, "unreadable"),
        (OUTDATED, "build v1 outdated"),
        (NO_HOME, "not found"),
    ],
)
def test_source_database_refuses_what_auto_calls_unusable(
    monkeypatch: pytest.MonkeyPatch, state: str, condition: str
) -> None:
    ship(monkeypatch, release_bundle(NEWER))
    build(state, monkeypatch)
    for _ in range(2):
        with pytest.raises(DatabaseNotReadyError) as raised:
            resolve("MIT", source="database")
        assert raised.value.condition == condition


@pytest.mark.parametrize("state", [USABLE, NEWER_BUILD])
def test_source_database_reads_a_usable_one(
    monkeypatch: pytest.MonkeyPatch, given: GivenWarnings, state: str
) -> None:
    ship(monkeypatch, release_bundle(NEWER))
    build(state, monkeypatch)
    for _ in range(3):
        assert resolve("MIT", source="database")["lists"][0]["source"] == "database"
    said = NEWER_BUILD_WARNING * 3  # each call: the filter is "always"
    assert given.lines() == (said if state == NEWER_BUILD else "")
    assert said_by_default(lambda: resolve("MIT", source="database")) == []


@pytest.mark.parametrize(
    "state", [MISSING, INVALID, EMPTY, UNREADABLE, OUTDATED, NO_HOME]
)
def test_auto_without_a_bundle_raises_the_database_error(
    monkeypatch: pytest.MonkeyPatch, state: str
) -> None:
    ship(monkeypatch, None)
    build(state, monkeypatch)
    for _ in range(2):
        with pytest.raises(DatabaseNotReadyError):
            resolve("MIT")
