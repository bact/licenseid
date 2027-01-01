# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""
Shared test configuration and fixtures for licenseid.
"""

import json
import re
import sqlite3
import sys
import uuid
import warnings
from collections.abc import Callable, Generator, Iterable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from unittest import mock

import pytest
import requests
from cli_verbose import with_verbose
from click.testing import CliRunner, Result
from packaged_list import database_of, fixture_bundle
from platform_files import PLATFORM_FILES
from resolver_corpus import corpus_db_path
from seed_sql import fill_norm_columns
from sqlite_closing import committing

from licenseid import (
    console,
    keptdetector,
    listindex,
    listsource,
    spdxdata,
    textcandidates,
    textentries,
    warning,
)
from licenseid.cli import cli
from licenseid.clicommon import printed_warnings
from licenseid.database import LicenseDatabase
from licenseid.dbconnection import Connections
from licenseid.dbschema import BUILD_VERSION, NORMALIZATION_VERSION
from licenseid.detector import LicenseDetector
from licenseid.errors import LicenseIdError
from licenseid.resolverinfo import list_info
from licenseid.resolvertypes import ListInfo
from licenseid.result import FieldValue, fields_line, read_text_field, record_json
from licenseid.textcorpus import TextCorpus
from licenseid.types import Detection, Method
from licenseid.wholetexts import Found

# tools/cli_matrix drives real shells and terminals (pwd, pty, termios): POSIX
# only, so its tests are not collected on Windows.
collect_ignore: list[str] = (
    ["test_cli_matrix.py", "test_cli_matrix_bundle.py", "test_cli_matrix_fifo.py"]
    if sys.platform == "win32"
    else []
)

# Tests that need POSIX permission bits, symlinks, signals or /bin/sh. On
# Windows chmod only sets a read-only flag and symlinks need a privilege.
posix_only = pytest.mark.skipif(
    sys.platform == "win32", reason="needs POSIX permissions, symlinks or signals"
)

# LEVEL: SUBJECT: CONDITION[: DETAIL][; ACTION] -- see AGENTS.md "CLI output".
# The subject is a lowercase word or file name; the condition starts
# lowercase or with a digit. DETAIL may be third-party text, so the end of
# the line is not constrained here.
DIAGNOSTIC_RE = re.compile(r"(ERROR|WARNING): [a-z][a-z0-9._-]*: [a-z0-9].*")


class GivenWarnings:
    """The :class:`licenseid.LicenseIdWarning` s a test's code gave."""

    def __init__(self, record: list[warnings.WarningMessage]) -> None:
        self._record = record

    def take(self) -> list[warning.LicenseIdWarning]:
        """The warnings given since the last take, in order; then forget
        them, as ``capsys.readouterr()`` does."""
        taken = [
            w.message
            for w in self._record
            if isinstance(w.message, warning.LicenseIdWarning)
        ]
        self._record.clear()
        return taken

    def conditions(self) -> set[str]:
        """:meth:`take`, as the set of their conditions: what a test that
        is about something else states of the warnings it gives."""
        return {w.condition for w in self.take()}

    def lines(self) -> str:
        """:meth:`take`, each warning as the CLI prints it: one ``WARNING:``
        line."""
        return "".join(f"WARNING: {w}\n" for w in self.take())


@pytest.fixture
def given() -> Generator[GivenWarnings, None, None]:
    """Record every LicenseIdWarning the test gives, a repeat included."""
    with warnings.catch_warnings(record=True) as record:
        warnings.simplefilter("always", warning.LicenseIdWarning)
        yield GivenWarnings(record)


def said_by_default(call: Callable[[], object]) -> list[str]:
    """The texts of the LicenseIdWarnings *call* gives a caller with no
    filter of its own for them (Python's ``default`` action). A new
    ``catch_warnings`` block each time, so Python's own registry (once per
    place) starts empty: a warning left out is one licenseid did not give
    (``licenseid.warning.once``). The ``given`` fixture records under
    ``always``, the filter that asks licenseid for every warning."""
    with warnings.catch_warnings(record=True) as record:
        warnings.simplefilter("default", warning.LicenseIdWarning)
        call()
    return [
        str(w.message)
        for w in record
        if isinstance(w.message, warning.LicenseIdWarning)
    ]


@dataclass
class FoundRows:
    """What ``textnames`` asks of the search of the texts an input holds: the
    row IDs it finds (*rows*, in file order, None for none), the one whose
    text comes first (*first*; unset: the row the search prefers, the
    answer's, so a test about something else keeps its answer), the calls it
    gets (the normalised input and the answer's row ID), and the rows of each
    corpus built (the real search is the work of ``wholetexts``, tested
    there)."""

    rows: list[str] | None = None
    first: str | None = None
    calls: list[tuple[str, str]] = field(default_factory=list)
    built: list[list[Any]] = field(default_factory=list)


@pytest.fixture
def found_rows(monkeypatch: pytest.MonkeyPatch) -> FoundRows:
    """Stand in for ``wholetexts.found_texts`` (as ``textcandidates`` calls
    it for ``textnames``, ``markerfloor`` and ``firsttext``) and for the corpus the
    database builds of the List texts (``textentries``; a real one, which
    Tier 2's word regions read): the test sets ``rows`` (and ``first``), and
    reads ``calls`` and ``built``. A detector made before the test would keep
    a corpus of its own: use a new one."""
    fake = FoundRows()

    class Recorded(TextCorpus):
        """The corpus class ``textentries`` builds with."""

        @classmethod
        def build(cls, rows: Iterable[Any]) -> TextCorpus:
            fake.built.append(list(rows))
            return TextCorpus.build(fake.built[-1])

    def search(norm_input: str, corpus: object, answer_id: str) -> Found | None:
        assert corpus is not None
        fake.calls.append((norm_input, answer_id))
        if not fake.rows:
            return None
        return Found(list(fake.rows), fake.first or answer_id)

    monkeypatch.setattr(textcandidates, "found_texts", search)
    monkeypatch.setattr(textentries, "TextCorpus", Recorded)
    return fake


@pytest.fixture
def printed() -> Generator[None, None, None]:
    """Print each LicenseIdWarning as the CLI does, in order with the
    progress lines: for a test of a step of ``update`` called on its own,
    whose standard error is the command's."""
    with printed_warnings():
        yield


@pytest.fixture(autouse=True)
def check_diagnostic_grammar(
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[None, None, None]:
    """Fail any test whose run prints an ERROR/WARNING line that breaks the
    message grammar. Violations are collected and reported at teardown, so
    a broad ``except Exception`` in the code under test cannot hide them."""
    violations: list[str] = []

    # pylint: disable-next=protected-access
    real_write = console._write

    def checked_write(text: str, end: str = "\n") -> None:
        if text.startswith(("ERROR:", "WARNING:")) and not DIAGNOSTIC_RE.fullmatch(
            text
        ):
            violations.append(text)
        real_write(text, end)

    monkeypatch.setattr(console, "_write", checked_write)

    # A library warning is no console line, but is worded as one.
    real_init = warning.LicenseIdWarning.__init__

    def checked_init(self: warning.LicenseIdWarning, *args: Any, **kwargs: Any) -> None:
        real_init(self, *args, **kwargs)
        if not DIAGNOSTIC_RE.fullmatch(f"WARNING: {self}"):
            violations.append(f"WARNING: {self}")

    monkeypatch.setattr(warning.LicenseIdWarning, "__init__", checked_init)
    # A test that ends mid progress line must not shift the next test's output.
    # pylint: disable-next=protected-access
    monkeypatch.setitem(console._state, "line_open", False)
    yield
    assert not violations, f"diagnostics break the message grammar: {violations}"


_REAL_GET = requests.get
_REAL_PACKAGED_BUNDLE = spdxdata.packaged_bundle


@pytest.fixture(autouse=True)
def offline(monkeypatch: pytest.MonkeyPatch) -> Generator[None, None, None]:
    """No test reaches the network or sees the snapshot a wheel build ships.
    A test fakes ``requests.get`` itself (``fake_requests_get``,
    ``release_fakes.serve``) and ships a snapshot of its own
    (``release_fakes.ship``). The packaged index ``resolve()`` keeps, and
    the fallback warnings it said, are forgotten before and after: a test
    sees only its own snapshot."""
    monkeypatch.setattr(
        requests,
        "get",
        mock.create_autospec(
            _REAL_GET, side_effect=requests.ConnectionError("offline: a test")
        ),
    )
    monkeypatch.setattr(
        spdxdata,
        "packaged_bundle",
        mock.create_autospec(_REAL_PACKAGED_BUNDLE, return_value=None),
    )
    _forget_packaged()
    yield
    _forget_packaged()


def _forget_packaged() -> None:
    listindex.reset_packaged_index()
    warning.reset_once()
    listsource.reset_choice()
    keptdetector.reset()


def seed_ready_metadata(db_path: str) -> None:
    """Record what an update records: the license list version and the current
    normalisation version. With at least one license row the database is then
    ready (see licenseid.dbcheck) and prints no normalisation warning. Safe to
    call on a database that already has these keys."""
    with committing(db_path, uri=True) as conn:
        conn.executemany(
            "INSERT OR REPLACE INTO db_metadata (key, value) VALUES (?, ?)",
            [
                ("license_list_version", "3.30"),
                ("normalization_version", NORMALIZATION_VERSION),
                ("build_version", BUILD_VERSION),
            ],
        )


def make_memory_db_path(name_prefix: str) -> tuple[str, sqlite3.Connection]:
    """Create a shared-cache in-memory SQLite DB with the licenseid schema
    initialised, for tests that seed their own rows directly via sqlite3.

    Returns (db_path, keep_alive_connection). A shared-cache in-memory DB
    is dropped the instant it has zero open connections, so the
    keep-alive connection is opened *before* constructing LicenseDatabase
    (whose own internal keep-alive connection is otherwise unreferenced
    and can be garbage-collected immediately after __init__ returns,
    which — since CPython deallocates it synchronously — can drop the
    shared-cache DB, including the schema __init__ just created, before
    the caller ever gets a chance to use it). Opening ours first ensures
    at least one connection is alive continuously across that handoff.
    Callers here only need the bare path (not a LicenseDatabase instance)
    to hand to LicenseDetector/MarkerDetector. The caller must
    close the returned connection (e.g. in a fixture's teardown) once the
    test is done with the DB.
    """
    db_id = str(uuid.uuid4())[:8]
    db_path = f"file:{name_prefix}_{db_id}?mode=memory&cache=shared"
    keep_alive = sqlite3.connect(db_path, uri=True)
    LicenseDatabase(db_path)
    seed_ready_metadata(db_path)
    return db_path, keep_alive


MIT_SEARCH_TEXT = (
    "permission is hereby granted free of charge to any person obtaining a copy"
)


def insert_mit_license(conn: sqlite3.Connection) -> None:
    """Add MIT (SPDX, OSI- and FSF-approved), indexed by MIT_SEARCH_TEXT."""
    conn.execute(
        "INSERT INTO licenses (license_id, name, is_spdx, is_osi_approved, "
        "is_fsf_libre) VALUES (?, ?, ?, ?, ?)",
        ("MIT", "MIT License", True, True, True),
    )
    conn.execute(
        "INSERT INTO license_texts (license_id, search_text) VALUES (?, ?)",
        ("MIT", MIT_SEARCH_TEXT),
    )
    fill_norm_columns(conn)


def make_mit_db_path(
    name_prefix: str, last_check_datetime: str
) -> tuple[str, sqlite3.Connection]:
    """make_memory_db_path() seeded with one license, MIT (SPDX, OSI- and
    FSF-approved), indexed by MIT_SEARCH_TEXT. Same keep-alive contract."""
    db_path, keep_alive = make_memory_db_path(name_prefix)
    with committing(db_path, uri=True) as conn:
        insert_mit_license(conn)
        conn.execute(
            "INSERT INTO db_metadata (key, value) VALUES (?, ?)",
            ("last_check_datetime", last_check_datetime),
        )
    return db_path, keep_alive


def make_ready_db_path(name_prefix: str) -> tuple[str, sqlite3.Connection]:
    """A database that is ready and silent: MIT, the license list version,
    a fresh check time and the current normalisation version, so a command
    on it prints no warning. Same keep-alive contract as make_memory_db_path."""
    return make_mit_db_path(name_prefix, datetime.now(timezone.utc).isoformat())


@pytest.fixture
def ordering_matcher() -> Generator[LicenseDetector, None, None]:
    """A detector over a one-license database, for tests that call its ordering
    methods directly (tests/test_match_ordering*.py)."""
    db_path, keep_alive = make_mit_db_path(
        "test_match_ordering", datetime.now(timezone.utc).isoformat()
    )
    yield LicenseDetector(db_path)
    keep_alive.close()


def assert_cached_tarball_removed(
    db: LicenseDatabase, tar_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """An unusable cached tarball (corrupt, truncated or unsafe) beside *db*
    is reported in one grammar line and deleted, and update downloads it
    again: here the network is down (the autouse ``offline`` fixture), so
    that is the error."""
    capsys.readouterr()
    name = re.escape(tar_path.name)
    version = tar_path.name.removeprefix("spdx-data-v").removesuffix(".tar.gz")
    with pytest.raises(LicenseIdError, match=rf"^{name}: download failed: "):
        db.update_from_remote(version=version, source="upstream")
    said = [line for line in capsys.readouterr().err.splitlines() if "WARNING" in line]
    assert [w for w in said if w.startswith(f"WARNING: {tar_path.name}")]
    assert re.fullmatch(rf"WARNING: {name}: cache unusable: .+; downloading", said[-1])
    assert not tar_path.exists()


# The keys of every detect() result and --json line (types.Detection).
RESULT_KEYS = frozenset(
    {
        "expression",
        "method",
        "exact",
        "score",
        "similarity",
        "coverage",
        "variant_stated",
        "same_text",
        "clauses",
        "exceptions",
        "texts",
        "is_spdx",
        "is_osi_approved",
        "is_fsf_libre",
        "lists",
    }
)

# The keys of a `detect --json` line: those, and the reason of no answer.
CLI_JSON_KEYS = RESULT_KEYS | {"reason"}


def _database_list() -> ListInfo:
    """The list a detection on a 3.29.0 database rests on, by resolve()'s
    builder."""
    lookup = mock.create_autospec(LicenseDatabase, instance=True)
    lookup.get_metadata.return_value = {"license_list_version": "3.29.0"}
    return list_info(lookup, "database")


DATABASE_LIST = _database_list()


def public_match(  # pylint: disable=too-many-arguments
    license_id: str = "MIT",
    *,
    method: Method = "tag",
    exact: bool = True,
    score: float = 1.0,
    similarity: float | None = None,
    coverage: float | None = None,
    variant_stated: bool | None = None,
    same_text: list[str] | None = None,
    texts: list[str] | None = None,
    exceptions: list[str] | None = None,
) -> Detection:
    """A result as detect() returns it, for the code that prints one."""
    return Detection(
        expression=license_id,
        method=method,
        exact=exact,
        score=score,
        similarity=similarity,
        coverage=coverage,
        variant_stated=variant_stated,
        same_text=same_text,
        clauses=None,
        exceptions=exceptions,
        texts=texts,
        is_spdx=True,
        is_osi_approved=True,
        is_fsf_libre=False,
        lists=[DATABASE_LIST],
    )


def invoke_match(db: str, *args: str, color: bool = False) -> Result:
    """``licenseid --db <db> detect <args>`` through click's runner."""
    return CliRunner().invoke(cli, ["--db", db, "detect", *args], color=color)


# What detect prints when it has no answer (exit 1): one record, every field
# empty but REASON, here "no match" (nothing was a candidate).
NO_DETECTION = (
    "EXPRESSION=\tMETHOD=\tEXACT=\tSCORE=\tSIMILARITY=\tCOVERAGE=\t"
    "VARIANT_STATED=\tSAME_TEXT=\tREASON=no match\tCLAUSES=\tEXCEPTIONS=\tTEXTS=\n"
)

# The flag each is-* command prints after EXPRESSION.
PREDICATE_KEYS = {
    "is-osi": "IS_OSI_APPROVED",
    "is-fsf": "IS_FSF_LIBRE",
    "is-spdx": "IS_SPDX",
}


# An expected result line is built by the writers the CLI uses
# (result.fields_line, result.record_json), never by hand: a value with a
# backslash (a Windows path) is escaped, and a hand-built line was not.
# tests/test_text_field.py and test_a_backslash_in_a_value_is_doubled hold
# the writers themselves to literal bytes.


def predicate_line(command: str, expression: str, answer: bool | None) -> str:
    """The line ``licenseid <command>`` prints: the ID judged (empty for
    none) and its flag."""
    record: dict[str, FieldValue] = {PREDICATE_KEYS[command]: answer}
    return fields_line(EXPRESSION=expression, **record) + "\n"


def predicate_json(command: str, expression: str | None, answer: bool | None) -> str:
    """The line ``licenseid <command> --json`` prints (RFC 8785)."""
    record: dict[str, FieldValue] = {PREDICATE_KEYS[command]: answer}
    return record_json(EXPRESSION=expression, **record) + "\n"


def clear_cache_line(status: str, path: object, *, as_json: bool = False) -> str:
    """The line ``licenseid clear-cache`` prints, or with *as_json* its
    object: the path written as a field (a backslash doubled)."""
    write = record_json if as_json else fields_line
    return write(STATUS=status, PATH=str(path)) + "\n"


def update_line(
    status: str, version: str, path: object, *, as_json: bool = False
) -> str:
    """The line ``licenseid update`` prints for the SPDX License List, or
    with *as_json* its object: the record names the list."""
    write = record_json if as_json else fields_line
    return (
        write(LIST="spdx-license-list", VERSION=version, STATUS=status, PATH=str(path))
        + "\n"
    )


def line_fields(line: str) -> dict[str, str]:
    """The ``KEY=VALUE`` fields of one result line, each value read back
    (``result.read_text_field``)."""
    pairs = (field.partition("=") for field in line.split("\t"))
    return {key: read_text_field(value) for key, _, value in pairs}


def json_lines(stdout: str) -> list[dict[str, Any]]:
    """The results `detect --json` printed: one JSON object per line."""
    return [json.loads(line) for line in stdout.splitlines()]


@pytest.fixture
def opened() -> Generator[list[sqlite3.Connection], None, None]:
    """Every database connection licenseid opens while the test runs."""
    conns: list[sqlite3.Connection] = []
    real = Connections.connect

    def track(
        self: Connections, write: bool = False, any_thread: bool = False
    ) -> sqlite3.Connection:
        conn = real(self, write=write, any_thread=any_thread)
        conns.append(conn)
        return conn

    with mock.patch.object(Connections, "connect", autospec=True, side_effect=track):
        yield conns


@pytest.fixture
def connects() -> Generator[list[bool], None, None]:
    """The ``write`` flag of every connection licenseid opens in the test."""
    flags: list[bool] = []
    real = Connections.connect

    def record(
        self: Connections, write: bool = False, any_thread: bool = False
    ) -> sqlite3.Connection:
        flags.append(write)
        return real(self, write=write, any_thread=any_thread)

    with mock.patch.object(Connections, "connect", autospec=True, side_effect=record):
        yield flags


def is_closed(conn: sqlite3.Connection) -> bool:
    """Whether *conn* was closed."""
    try:
        conn.execute("SELECT 1")
    except sqlite3.ProgrammingError:
        return True
    return False


def leftover_tmp_files(directory: Path) -> list[Path]:
    """Temporary files (*.tmp) left in *directory*."""
    return list(directory.glob("*.tmp"))


def fake_requests_get(
    monkeypatch: pytest.MonkeyPatch,
    text: str = "",
    error: Exception | None = None,
    status_error: bool = False,
) -> mock.MagicMock:
    """Replace requests.get with an autospec'd fake returning *text*, or
    raising *error* / an HTTP status error."""
    response = mock.create_autospec(requests.Response, instance=True)
    response.text = text
    if status_error:
        response.raise_for_status.side_effect = requests.HTTPError("503")
    fake: mock.MagicMock = mock.create_autospec(_REAL_GET, return_value=response)
    if error is not None:
        fake.side_effect = error
    monkeypatch.setattr(requests, "get", fake)
    return fake


@pytest.fixture(scope="session")
def corpus_db() -> Generator[LicenseDatabase, None, None]:
    """A database of the whole SPDX 3.29.0 List (every licence and exception,
    the text of the near neighbours of the resolver corpus), built once per
    session. Read only: a test must not write to it."""
    for path in corpus_db_path("corpus", make_memory_db_path):
        yield LicenseDatabase(path, create=False)


@pytest.fixture(scope="session")
def bundle_db(tmp_path_factory: pytest.TempPathFactory) -> LicenseDatabase:
    """The database ``update --source packaged`` builds from
    ``packaged_list.fixture_bundle()`` (the 3.29.0 List of the fixtures),
    built once per session. Read only: a test must not write to it."""
    path = tmp_path_factory.mktemp("bundle_db") / "licenses.db"
    return database_of(fixture_bundle(), path)


def pytest_addoption(parser: pytest.Parser) -> None:
    """Add custom command line options for pytest."""
    parser.addoption(
        "--run-benchmark",
        action="store_true",
        default=False,
        help="run benchmark tests",
    )


def pytest_configure(config: pytest.Config) -> None:
    """Register custom markers."""
    config.addinivalue_line("markers", "benchmark: mark test as a benchmark")
    config.addinivalue_line(
        "markers",
        "platform: the test file depends on the operating system "
        "(tests/platform_files.py); CI runs only these on Windows",
    )
    config.addinivalue_line(
        "markers",
        "terse_cli: the test sees detect/resolve with the command line as "
        "written (the default prints the expression alone), not with -v added",
    )


@pytest.fixture(autouse=True)
def verbose_cli(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Add ``-v`` to every ``detect`` and ``resolve`` run through click's
    ``CliRunner`` (``cli_verbose``): most tests read the full record. A test
    marked ``terse_cli`` runs the command line as written."""
    if request.node.get_closest_marker("terse_cli"):
        return
    invoke = CliRunner.invoke

    def verbose_invoke(
        self: CliRunner, cli_obj: Any, *args: Any, **kwargs: Any
    ) -> Result:
        if args and isinstance(args[0], (list, tuple)):
            args = (with_verbose(args[0]), *args[1:])
        return invoke(self, cli_obj, *args, **kwargs)

    monkeypatch.setattr(CliRunner, "invoke", verbose_invoke)


# pytest puts the running test's ID in PYTEST_CURRENT_TEST, and Windows
# refuses an environment variable over 32,767 characters: a huge parameter
# used as its own ID errors there only. Give such a parameter a short id.
MAX_TEST_ID = 300


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    """Refuse an overlong test ID; skip benchmark tests by default."""
    long_ids = [item.nodeid[:80] for item in items if len(item.nodeid) > MAX_TEST_ID]
    if long_ids:
        raise pytest.UsageError(
            f"test IDs over {MAX_TEST_ID} characters; give the parameter an id: "
            + ", ".join(long_ids)
        )
    for item in items:
        if item.path.name in PLATFORM_FILES:
            item.add_marker(pytest.mark.platform)
    if config.getoption("--run-benchmark"):
        # --run-benchmark given in cli: do not skip benchmark tests
        return
    skip_benchmark = pytest.mark.skip(reason="need --run-benchmark option to run")
    for item in items:
        if "benchmark" in item.keywords:
            item.add_marker(skip_benchmark)
