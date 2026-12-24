# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A flag or a fingerprint weight stored as a text or a blob, which no build
writes, is a file edited by hand: ``bool('false')`` read it as true, so
``is-osi`` said yes (tech-debt roadmap, item 75). Every reader refuses such a
file as ``empty`` (``dbcache.flag``), and ``update`` rebuilds it. NULL, a
REAL and 2 read as SQL reads them."""
# pylint: disable=missing-function-docstring

import shutil
import warnings
from pathlib import Path

import pytest
import requests
from click.testing import CliRunner
from db_asserts import (  # noqa: F401  # pylint: disable=unused-import
    UPDATE_ACTION,
    safe_home,
)
from db_variants import writer
from list_entries import exc_entry, lic_entry
from packaged_list import database_of, synthetic_bundle
from release_fakes import ship
from sqlite_closing import committing

import licenseid
from licenseid.cli import cli
from licenseid.database import LicenseDatabase
from licenseid.dbreads import candidate_rows, list_flags
from licenseid.dbverdict import rebuild_refusal
from licenseid.errors import DatabaseNotReadyError
from licenseid.types import SpdxLicenseEntry

_MIT_TEXT = (
    "Permission is hereby granted, free of charge, to any person obtaining a"
    " copy of this software and associated documentation files, to deal in"
    " the Software without restriction, subject to the following conditions:"
    " the above copyright notice shall be included in all copies."
)
_ISC_TEXT = (
    "Permission to use, copy, modify, and distribute this software for any"
    " purpose with or without fee is hereby granted, provided that the above"
    " copyright notice and this permission notice appear in all copies."
)

URL = "https://opensource.org/license/mit"


def _osi(entry: SpdxLicenseEntry) -> SpdxLicenseEntry:
    entry["isOsiApproved"] = True
    return entry


RAW = synthetic_bundle(
    (
        _osi(lic_entry("MIT", "MIT License", see_also=[URL])),
        lic_entry("ISC", "ISC License"),
    ),
    {"MIT": _MIT_TEXT, "ISC": _ISC_TEXT},
    (exc_entry("LLVM-exception", "LLVM Exception"),),
)
FLAGS = ("is_spdx", "is_osi_approved", "is_fsf_libre", "is_high_usage", "is_deprecated")
NOT_BUILT = ("'false'", "'true'", "x'00'")


@pytest.fixture(name="fresh", scope="module")
def _fresh(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A database of this build, built once: tests copy it."""
    return database_of(RAW, tmp_path_factory.mktemp("fresh") / "licenses.db").db_path


def _edited(fresh: Path, path: Path, statement: str) -> Path:
    shutil.copyfile(fresh, path)
    with writer(path) as conn:
        conn.execute(statement)
    return path


def _cli(path: Path, *args: str) -> tuple[int, str]:
    result = CliRunner().invoke(cli, [f"--db={path}", *args])
    return result.exit_code, result.stderr


def _empty(path: Path) -> str:
    return f"ERROR: database: empty: {path}{UPDATE_ACTION}\n"


def _update(path: Path) -> bool:
    """``update --source packaged`` of RAW, with no network."""
    with pytest.MonkeyPatch.context() as patch, warnings.catch_warnings():
        warnings.simplefilter("ignore", licenseid.LicenseIdWarning)
        ship(patch, RAW)
        patch.setattr(requests, "get", _offline)
        return LicenseDatabase(str(path)).update_from_remote(
            source="packaged", use_cache=False
        )


def _offline(*_: object, **__: object) -> None:
    raise requests.ConnectionError("offline: test_text_flags")


def test_the_fresh_file_answers(fresh: Path, tmp_path: Path) -> None:
    path = shutil.copyfile(fresh, tmp_path / "licenses.db")
    assert _cli(path, "is-osi", "--id", "MIT")[0] == 0
    assert _cli(path, "is-osi", "--id", "ISC")[0] == 1
    assert _cli(path, "detect", "--text", _MIT_TEXT)[0] == 0
    assert _cli(path, "resolve", "MIT WITH LLVM-exception")[0] == 0
    assert _cli(path, "resolve", URL)[0] == 0
    with committing(path) as conn:
        assert rebuild_refusal(conn, str(path)) is None


@pytest.mark.parametrize("value", NOT_BUILT, ids=["false", "true", "blob"])
@pytest.mark.parametrize("column", FLAGS)
@pytest.mark.parametrize(
    "args",
    [
        ("is-osi", "--id", "MIT"),
        ("is-osi", "MIT"),
        ("detect", "--id", "MIT"),
        ("detect", "--text", _MIT_TEXT),
        ("resolve", "MIT"),
    ],
    ids=["is-osi-id", "is-osi-value", "detect-id", "detect-text", "resolve"],
)
def test_a_flag_written_as_text_is_an_empty_database(
    fresh: Path, tmp_path: Path, column: str, value: str, args: tuple[str, ...]
) -> None:
    statement = f"UPDATE licenses SET {column} = {value} WHERE license_id = 'MIT'"
    path = _edited(fresh, tmp_path / "licenses.db", statement)
    assert _cli(path, *args) == (2, _empty(path))


@pytest.mark.parametrize("column", FLAGS)
def test_a_text_flag_of_a_row_a_search_reads_is_an_empty_database(
    fresh: Path, tmp_path: Path, column: str
) -> None:
    """The search of a text reads the flags of every row (the filters) and
    of each candidate, not only the answer's: a flag a lookup refuses is
    refused there too, as the lookups refuse a row where they read it."""
    statement = f"UPDATE licenses SET {column} = 'false' WHERE license_id = 'ISC'"
    path = _edited(fresh, tmp_path / "licenses.db", statement)
    assert _cli(path, "detect", "--text", _MIT_TEXT) == (2, _empty(path))
    assert _cli(path, "is-osi", "--id", "MIT")[0] == 0  # MIT's row alone


@pytest.mark.parametrize("column", FLAGS[:4])
def test_the_filters_read_no_text_flag(
    fresh: Path, tmp_path: Path, column: str
) -> None:
    """``list_flags`` reads four flags of every row, apart from the names."""
    statement = f"UPDATE licenses SET {column} = 'false' WHERE license_id = 'ISC'"
    db = LicenseDatabase(
        str(_edited(fresh, tmp_path / "l.db", statement)), create=False
    )
    with pytest.raises(DatabaseNotReadyError, match="^database: empty: "):
        list_flags(db)


@pytest.mark.parametrize("column", FLAGS)
def test_a_candidate_reads_no_text_flag(
    fresh: Path, tmp_path: Path, column: str
) -> None:
    """``candidate_rows`` reads the flags of a candidate's row as stored."""
    statement = f"UPDATE licenses SET {column} = 'false' WHERE license_id = 'ISC'"
    db = LicenseDatabase(
        str(_edited(fresh, tmp_path / "l.db", statement)), create=False
    )
    assert [row["license_id"] for row in candidate_rows(db, ["MIT"])] == ["MIT"]
    with pytest.raises(DatabaseNotReadyError, match="^database: empty: "):
        candidate_rows(db, ["ISC"])


def test_an_exception_flag_written_as_text_is_an_empty_database(
    fresh: Path, tmp_path: Path
) -> None:
    statement = "UPDATE exceptions SET is_deprecated = 'false'"
    path = _edited(fresh, tmp_path / "licenses.db", statement)
    assert _cli(path, "resolve", "MIT WITH LLVM-exception") == (2, _empty(path))


def test_a_url_flag_written_as_text_is_an_empty_database(
    fresh: Path, tmp_path: Path
) -> None:
    """``'false'`` read as true said a licence's page names an exception."""
    statement = "UPDATE license_urls SET is_exception = 'false'"
    path = _edited(fresh, tmp_path / "licenses.db", statement)
    assert _cli(path, "resolve", URL) == (2, _empty(path))


def test_a_fingerprint_weight_written_as_text_is_an_empty_database(
    fresh: Path, tmp_path: Path
) -> None:
    path = _edited(
        fresh,
        tmp_path / "licenses.db",
        "UPDATE license_fingerprints SET idf_norm = 'x'",
    )
    with committing(path) as conn:
        (rows,) = conn.execute("SELECT count(*) FROM license_fingerprints").fetchone()
    assert rows > 0  # else the case tests nothing
    assert _cli(path, "detect", "--text", _MIT_TEXT) == (2, _empty(path))


@pytest.mark.parametrize(
    ("value", "exit_code"),
    [("NULL", 1), ("0.0", 1), ("2", 0), ("'1'", 0), ("'0'", 1)],
    ids=["null", "real", "two", "text-one", "text-zero"],
)
def test_a_flag_sql_reads_is_read_as_sql_reads_it(
    fresh: Path, tmp_path: Path, value: str, exit_code: int
) -> None:
    """A BOOLEAN column stores '1' and '0' as integers: no text is left."""
    statement = (
        f"UPDATE licenses SET is_osi_approved = {value} WHERE license_id = 'MIT'"
    )
    path = _edited(fresh, tmp_path / "licenses.db", statement)
    assert _cli(path, "is-osi", "--id", "MIT")[0] == exit_code
    with committing(path) as conn:
        assert rebuild_refusal(conn, str(path)) is None


#: Each column the rebuild scan reads, as ``table.column``.
SCANNED = [
    *(f"licenses.{flag}" for flag in FLAGS),
    "exceptions.is_deprecated",
    "license_fingerprints.idf_norm",
    "license_urls.is_exception",
]


@pytest.mark.parametrize("value", ["'false'", "x'01'"], ids=["text", "blob"])
@pytest.mark.parametrize("column", SCANNED)
def test_update_rebuilds_a_file_with_a_text_flag(
    fresh: Path, tmp_path: Path, column: str, value: str
) -> None:
    table, name = column.split(".")
    statement = f"UPDATE {table} SET {name} = {value}"
    path = _edited(fresh, tmp_path / "licenses.db", statement)
    with committing(path) as conn:
        refusal = rebuild_refusal(conn, str(path))
    assert refusal is not None and refusal[0] == "empty"
    assert _update(path) is True
    assert _cli(path, "is-osi", "--id", "MIT")[0] == 0
    assert _cli(path, "is-osi", "--id", "ISC")[0] == 1
