# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""One ``detect()`` call reads one build of the database: an ``update`` that
lands during the call makes it match once more, in one read transaction
(roadmap item 75)."""

import contextlib
import shutil
import sqlite3
from collections.abc import Callable, Iterator
from pathlib import Path
from unittest import mock

import pytest
from conftest import GivenWarnings
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from db_variants import writer
from list_entries import lic_entry
from packaged_list import database_of, synthetic_bundle

from licenseid import warning
from licenseid.database import LicenseDatabase, list_texts
from licenseid.dbcache import TableCache
from licenseid.detector import LicenseDetector
from licenseid.detectrequest import target_text_of

BODY = (
    "permission is granted to use copy modify and share this work for any"
    " purpose provided that this notice appears in every copy of it"
)
RAW = synthetic_bundle(
    (lic_entry("MIT", "MIT License"), lic_entry("ISC", "ISC License")),
    {"MIT": BODY, "ISC": "Text of the ISC licence."},
)


@pytest.fixture(name="fresh", scope="module")
def _fresh(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A database of this build, built once: tests copy it."""
    return database_of(RAW, tmp_path_factory.mktemp("fresh") / "licenses.db").db_path


def _rebuild(path: Path, version: str) -> None:
    """What another run's ``update`` to *version* changes that a call reads:
    the stamp and the list version."""
    with writer(path) as conn:
        conn.execute(
            "UPDATE db_metadata SET value = ? WHERE key = 'last_update_datetime'",
            (f"2030-01-01T00:00:00+00:00 {version}",),
        )
        conn.execute(
            "UPDATE db_metadata SET value = ? WHERE key = 'license_list_version'",
            (version,),
        )


def _locked(path: Path) -> bool:
    """Whether another connection, waiting for no lock, cannot write *path*
    now."""
    with contextlib.closing(sqlite3.connect(path, timeout=0)) as conn:
        try:
            conn.execute("BEGIN EXCLUSIVE")  # no reader may hold the file
        except sqlite3.OperationalError as exc:
            return "locked" in str(exc)
        conn.rollback()
    return False


def _during_fingerprints(
    act: Callable[[int], None],
) -> contextlib.AbstractContextManager[object]:
    """Run *act* with the count of reads so far each time a call reads the
    fingerprint hits: after Tier 1's transaction, before ``lists``."""
    real = LicenseDatabase.find_fingerprint_hits
    calls: list[int] = []

    def hits(self: LicenseDatabase, norm_input: str) -> dict[str, float]:
        calls.append(1)
        act(len(calls))
        return real(self, norm_input)

    return mock.patch.object(LicenseDatabase, "find_fingerprint_hits", hits)


def test_an_update_during_a_call_is_matched_again(fresh: Path, tmp_path: Path) -> None:
    """The first pass read Tier 1 from one build and the fingerprints and
    ``lists`` from the next: the answer is the second pass's, all of one
    build, read while no ``update`` could commit."""
    path = tmp_path / "licenses.db"
    shutil.copyfile(fresh, path)
    detector = LicenseDetector(str(path))
    passes: list[bool] = []

    def act(call: int) -> None:
        if call == 1:
            _rebuild(path, "9.98")
        passes.append(_locked(path))

    with _during_fingerprints(act):
        found = detector.detect(BODY)
    assert passes == [False, True]  # the second pass in one transaction
    assert found[0]["expression"] == "MIT"
    assert [info["version"] for info in found[0]["lists"]] == ["9.98"]


def test_a_call_no_update_crosses_is_matched_once(fresh: Path, tmp_path: Path) -> None:
    """No second pass, and no lock held through Tier 2."""
    path = tmp_path / "licenses.db"
    shutil.copyfile(fresh, path)
    detector = LicenseDetector(str(path))
    passes: list[bool] = []
    with _during_fingerprints(lambda _: passes.append(_locked(path))):
        assert detector.detect(BODY)[0]["expression"] == "MIT"
    assert passes == [False]


def test_an_update_before_the_call_is_no_rebuild_during_it(
    fresh: Path, tmp_path: Path
) -> None:
    """The stamp the block's first read saw is the one compared."""
    path = tmp_path / "licenses.db"
    shutil.copyfile(fresh, path)
    detector = LicenseDetector(str(path))
    assert detector.detect(BODY)
    _rebuild(path, "9.98")
    passes: list[bool] = []
    with _during_fingerprints(lambda _: passes.append(_locked(path))):
        found = detector.detect(BODY)
    assert passes == [False]
    assert [info["version"] for info in found[0]["lists"]] == ["9.98"]


def test_the_stamp_is_read_anew_in_a_block(fresh: Path, tmp_path: Path) -> None:
    """``ListTexts.stamp`` reads the file again, inside a block too."""
    path = tmp_path / "licenses.db"
    shutil.copyfile(fresh, path)
    db = LicenseDatabase(str(path), create=False)
    with db.reading():
        first = list_texts(db).stamp()
        assert list_texts(db).stamp() == first
        _rebuild(path, "9.98")
        assert list_texts(db).stamp() != first


def _during_public(
    path: Path, passes: list[str]
) -> contextlib.AbstractContextManager[object]:
    """Note each run of a call's public form, and rebuild *path* during the
    first."""
    real = LicenseDetector._public  # pylint: disable=protected-access

    def public(self: LicenseDetector, raw: object) -> object:
        passes.append("run")
        if len(passes) == 1:
            _rebuild(path, "9.98")
        return real(self, raw)  # type: ignore[arg-type]

    return mock.patch.object(LicenseDetector, "_public", public)


def test_the_warnings_of_a_dropped_run_are_not_given(
    fresh: Path, tmp_path: Path, given: GivenWarnings
) -> None:
    """Under ``always`` each warning comes once: the run that answers gives
    its own, the dropped one none."""
    path = tmp_path / "licenses.db"
    shutil.copyfile(fresh, path)
    detector = LicenseDetector(str(path))
    given.take()
    passes: list[str] = []
    with _during_public(path, passes):
        detector.detect("permission granted")
    assert passes == ["run", "run"]
    assert [w.condition for w in given.take()] == ["too few words for text"]


def test_the_warnings_of_one_run_are_given(
    fresh: Path, tmp_path: Path, given: GivenWarnings
) -> None:
    """Held back, then given, by a call no ``update`` crosses."""
    path = tmp_path / "licenses.db"
    shutil.copyfile(fresh, path)
    detector = LicenseDetector(str(path))
    given.take()
    detector.detect("permission granted")
    assert [w.condition for w in given.take()] == ["too few words for text"]


def test_a_file_is_read_once(fresh: Path, tmp_path: Path) -> None:
    """The second run matches the text the first read, not the file again."""
    path = tmp_path / "licenses.db"
    shutil.copyfile(fresh, path)
    source = tmp_path / "LICENSE"
    source.write_text(BODY, encoding="utf-8")
    detector = LicenseDetector(str(path))
    passes: list[str] = []
    with (
        _during_public(path, passes),
        mock.patch("licenseid.detector.target_text_of", wraps=target_text_of) as read,
    ):
        found = detector.detect(file_path=str(source))
    assert passes == ["run", "run"]
    assert read.call_count == 1
    assert found[0]["expression"] == "MIT"


def test_a_file_the_cli_read_is_matched_again(fresh: Path, tmp_path: Path) -> None:
    """``_detect_file`` (the CLI's) runs once more too."""
    path = tmp_path / "licenses.db"
    shutil.copyfile(fresh, path)
    detector = LicenseDetector(str(path))
    passes: list[str] = []
    with _during_public(path, passes):
        # pylint: disable-next=protected-access
        found = detector._detect_file(BODY, "LICENSE")
    assert passes == ["run", "run"]
    assert [info["version"] for info in found[0]["lists"]] == ["9.98"]


def test_an_update_before_a_call_in_an_outer_block_is_no_rebuild(
    fresh: Path, tmp_path: Path
) -> None:
    """Calls in one ``reading()`` block compare their own stamps: an update
    before a call does not run it twice."""
    path = tmp_path / "licenses.db"
    shutil.copyfile(fresh, path)
    detector = LicenseDetector(str(path))
    with detector.db.reading():
        assert detector.detect(BODY)
        _rebuild(path, "9.98")
        passes: list[bool] = []
        with _during_fingerprints(lambda _: passes.append(_locked(path))):
            found = detector.detect(BODY)
    assert passes == [False]
    assert [info["version"] for info in found[0]["lists"]] == ["9.98"]


def test_an_update_before_tier_1_is_matched_again(fresh: Path, tmp_path: Path) -> None:
    """Tier 1's transaction reads the stamp again and drops the older reads:
    the stamp compared is still the one the call's first read saw."""
    path = tmp_path / "licenses.db"
    shutil.copyfile(fresh, path)
    detector = LicenseDetector(str(path))
    real = TableCache.snapshot
    entered: list[int] = []

    @contextlib.contextmanager
    def snapshot(self: TableCache) -> Iterator[None]:
        entered.append(1)
        if len(entered) == 1:
            _rebuild(path, "9.98")
        with real(self):
            yield

    passes: list[bool] = []
    with (
        mock.patch.object(TableCache, "snapshot", snapshot),
        _during_fingerprints(lambda _: passes.append(_locked(path))),
    ):
        found = detector.detect(BODY)
    assert passes == [False, True]
    assert [info["version"] for info in found[0]["lists"]] == ["9.98"]


def test_held_warnings_are_given_when_the_block_raises(given: GivenWarnings) -> None:
    """A block left by an exception gives what it held."""
    with pytest.raises(LookupError), warning.held() as said:
        warning.warn("input", "empty")
        assert not given.take()
        raise LookupError
    assert said and [w.condition for w in given.take()] == ["empty"]


def test_held_warnings_of_once_are_noted_when_held(given: GivenWarnings) -> None:
    """A ``kept`` block notes a warning held back once, not again when it is
    given."""
    with warning.kept() as noted, warning.once(), warning.held() as said:
        warning.warn("input", "empty")
    assert noted == [("input", "empty", None, None)]
    with warning.kept() as later:
        warning.give(said)
    assert not later
    assert [w.condition for w in given.take()] == ["empty"]
