# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A kept detector whose file is rebuilt or replaced under it judges the file
again at its new stamp: a file of 0.9.4 put in its place is refused as at
opening, never read for its names (roadmap item 75)."""

import contextlib
import shutil
from collections.abc import Callable, Iterator
from pathlib import Path
from unittest import mock

import pytest
from db_asserts import (  # noqa: F401  # pylint: disable=unused-import
    UPDATE_ACTION,
    safe_home,
)
from db_variants import writer
from list_entries import lic_entry
from older_shapes import BUILD_7
from packaged_list import database_of, synthetic_bundle

from licenseid import dbcache, dbverdict
from licenseid.database import LicenseDatabase
from licenseid.detector import LicenseDetector
from licenseid.errors import DatabaseNotReadyError

# The texts name no licence: only the text tiers answer TEXT.
BODY = (
    "permission is granted to use copy modify and share this work for any"
    " purpose provided that this notice appears in every copy of it"
)
RAW = synthetic_bundle(
    (lic_entry("MIT", "MIT License"), lic_entry("ISC", "ISC License")),
    {"MIT": BODY, "ISC": "Text of the ISC licence."},
)
OUTDATED_7 = f"database: build v7 outdated: current v12{UPDATE_ACTION}"
TEXT = BODY

CALLS: dict[str, Callable[[LicenseDetector], object]] = {
    "license_id": lambda d: d.detect(license_id="MIT"),
    "name": lambda d: d.detect("MIT License"),
    "text": lambda d: d.detect(TEXT),
    "is_spdx": lambda d: d.is_spdx(license_id="MIT"),
}


@pytest.fixture(name="fresh", scope="module")
def _fresh(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A database of this build, built once: tests copy it."""
    return database_of(RAW, tmp_path_factory.mktemp("fresh") / "licenses.db").db_path


def _restamped(fresh: Path, path: Path, script: str = "") -> Path:
    """A copy of *fresh* at *path*, changed by *script*, with a new
    ``last_update_datetime``, as another run's file has."""
    shutil.copyfile(fresh, path)
    with writer(path) as conn:
        if script:
            conn.executescript(script)
        conn.execute(
            "UPDATE db_metadata SET value = '2020-01-01T00:00:00+00:00'"
            " WHERE key = 'last_update_datetime'"
        )
    return path


@contextlib.contextmanager
def _verdicts() -> Iterator[mock.Mock]:
    """Every verdict the kept handle makes again."""
    spy = mock.Mock(wraps=dbverdict.connection_refusal)
    with mock.patch.object(dbcache, "connection_refusal", spy):
        yield spy


HANDLE_CALLS: dict[str, Callable[[LicenseDatabase], object]] = {
    "get_license_details": lambda db: db.get_license_details("MIT"),
    "get_license_by_name": lambda db: db.get_license_by_name("MIT License"),
    "get_exception_details": lambda db: db.get_exception_details("X"),
    "get_metadata": lambda db: db.get_metadata(),
    "find_fingerprint_hits": lambda db: db.find_fingerprint_hits(BODY),
}


@pytest.mark.parametrize("call", sorted(HANDLE_CALLS))
def test_a_handle_that_only_reads_refuses_a_file_of_0_9_4_put_in_place(
    fresh: Path, tmp_path: Path, call: str
) -> None:
    """Each public lookup of the handle, also those that read no kept
    table."""
    path = tmp_path / "licenses.db"
    shutil.copyfile(fresh, path)
    handle = LicenseDatabase(str(path), create=False)
    assert handle.get_license_details("MIT")
    shutil.copyfile(_restamped(fresh, tmp_path / "older.db", BUILD_7), path)
    with pytest.raises(DatabaseNotReadyError) as raised:
        HANDLE_CALLS[call](handle)
    assert str(raised.value) == OUTDATED_7


@pytest.mark.parametrize("call", sorted(CALLS))
def test_a_file_of_0_9_4_put_in_place_is_refused(
    fresh: Path, tmp_path: Path, call: str
) -> None:
    """Names and texts alike, at every later call: 0.10.4 answered from
    it."""
    path = tmp_path / "licenses.db"
    shutil.copyfile(fresh, path)
    detector = LicenseDetector(str(path))
    assert detector.detect(TEXT)[0]["expression"] == "MIT"
    older = _restamped(fresh, tmp_path / "older.db", BUILD_7)
    shutil.copyfile(older, path)  # in place: the same file, new bytes
    for _ in range(2):
        with pytest.raises(DatabaseNotReadyError) as raised:
            CALLS[call](detector)
        assert str(raised.value) == OUTDATED_7


def test_a_file_rebuilt_to_this_build_is_judged_once_and_read(
    fresh: Path, tmp_path: Path
) -> None:
    """Another run's update: judged again once, then read."""
    path = tmp_path / "licenses.db"
    shutil.copyfile(fresh, path)
    detector = LicenseDetector(str(path))
    assert detector.detect(license_id="MIT")
    _restamped(fresh, tmp_path / "rebuilt.db")
    shutil.copyfile(tmp_path / "rebuilt.db", path)
    with _verdicts() as spy:
        assert detector.detect(license_id="MIT")[0]["expression"] == "MIT"
        assert detector.detect(TEXT)
    assert spy.call_count == 1


def test_a_handle_that_judges_nothing_at_opening_judges_nothing_after(
    fresh: Path, tmp_path: Path
) -> None:
    """A handle that may write (``update``'s) rebuilds the file itself: its
    new stamp is no file to judge."""
    path = tmp_path / "licenses.db"
    shutil.copyfile(fresh, path)
    handle = LicenseDatabase(str(path))
    assert handle.get_license_details("MIT")
    _restamped(fresh, tmp_path / "rebuilt.db")
    shutil.copyfile(tmp_path / "rebuilt.db", path)
    with _verdicts() as spy:
        assert handle.get_license_details("MIT")
    assert spy.call_count == 0


def test_the_first_stamp_read_is_no_rebuild(fresh: Path, tmp_path: Path) -> None:
    """The verdict at opening stands for the stamp it saw."""
    path = tmp_path / "licenses.db"
    shutil.copyfile(fresh, path)
    with _verdicts() as spy:
        detector = LicenseDetector(str(path))
        assert detector.detect(license_id="MIT")
        assert detector.detect(TEXT)
    assert spy.call_count == 0
