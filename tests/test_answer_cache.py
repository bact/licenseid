# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``LicenseDetector(keep_answers=N)``: the answer of a text met before is
kept, and nothing but the time tells (roadmap item 76)."""
# pylint: disable=missing-function-docstring

import itertools
import os
import shutil
import sqlite3
import threading
import warnings
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from unittest import mock

import pytest
from conftest import GivenWarnings, make_mit_db_path, said_by_default
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from db_variants import writer
from packaged_list import UNNAMED_TEXT, two_licences_database

from licenseid import answercache, warning
from licenseid.detector import LicenseDetector
from licenseid.errors import InvalidInputError
from licenseid.onebuild import one_build
from licenseid.textnames import skipped
from licenseid.types import DetectOptions
from licenseid.variants import output_bar
from licenseid.warning import LicenseIdWarning

BODY = UNNAMED_TEXT
SHORT = "permission granted"  # warns: too few words for text
GIBBERISH = " ".join(f"zqx{n}vk" for n in range(30))


@pytest.fixture(name="fresh", scope="module")
def _fresh(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return two_licences_database(tmp_path_factory.mktemp("fresh"))


@pytest.fixture(name="path")
def _path(fresh: Path, tmp_path: Path) -> Path:
    path = tmp_path / "licenses.db"
    shutil.copyfile(fresh, path)
    return path


@pytest.fixture(name="matched")
def _matched() -> Iterator[list[str]]:
    """The texts matched in full, in order."""
    real = LicenseDetector._match_target  # pylint: disable=protected-access
    texts: list[str] = []

    def match(self: LicenseDetector, text: str, *rest: Any) -> Any:
        texts.append(text)
        return real(self, text, *rest)

    with mock.patch.object(LicenseDetector, "_match_target", match):
        yield texts


def test_a_text_met_again_is_not_matched_again(
    path: Path, matched: list[str], opened: list[sqlite3.Connection]
) -> None:
    detector = LicenseDetector(path, keep_answers=2)
    first = detector.detect(BODY)
    assert first[0]["expression"] == "MIT"
    opened.clear()
    assert detector.detect(BODY) == first
    assert matched == [BODY]
    assert len(opened) == 1  # to read the stamp


def test_nothing_is_kept_unless_asked(
    path: Path, matched: list[str], opened: list[sqlite3.Connection]
) -> None:
    detector = LicenseDetector(path)
    opened.clear()
    assert detector.detect(BODY) == detector.detect(BODY)
    assert matched == [BODY, BODY]
    assert len(opened) == 2  # one a call: no stamp is read for a key


def test_no_answer_is_kept_too(path: Path, matched: list[str]) -> None:
    detector = LicenseDetector(path, keep_answers=2)
    assert detector.detect(GIBBERISH) == detector.detect(GIBBERISH) == []
    assert matched == [GIBBERISH]


def test_a_caller_may_change_its_answer(path: Path) -> None:
    """The first caller's answer and a later one's are copies."""
    detector = LicenseDetector(path, keep_answers=2)
    plain = LicenseDetector(path).detect(BODY)
    for _ in range(3):
        found = detector.detect(BODY)
        assert found == plain
        found[0]["lists"].clear()
        found[0]["expression"] = "changed"
        found.append(found[0])


def test_the_oldest_used_answer_is_dropped(path: Path, matched: list[str]) -> None:
    detector = LicenseDetector(path, keep_answers=2)
    texts = [f"{BODY} {word}" for word in ("one", "two", "three")]
    detector.detect(texts[0])
    detector.detect(texts[1])
    detector.detect(texts[0])  # used again: the second is now the oldest
    detector.detect(texts[2])
    matched.clear()
    detector.detect(texts[0])
    detector.detect(texts[2])
    assert not matched
    detector.detect(texts[1])
    assert matched == [texts[1]]


def test_an_answer_too_large_is_not_kept(path: Path, matched: list[str]) -> None:
    detector = LicenseDetector(path, keep_answers=2)
    with mock.patch.object(answercache, "MAX_ANSWER_BYTES", 10):
        detector.detect(BODY)
        detector.detect(BODY)
    assert len(matched) == 2


def test_the_warnings_count_in_the_size(
    path: Path, matched: list[str], given: GivenWarnings
) -> None:
    detector = LicenseDetector(path, keep_answers=2)
    with mock.patch.object(answercache, "MAX_ANSWER_BYTES", 10):
        assert detector.detect(SHORT) == detector.detect(SHORT) == []
    assert given.conditions() == {"too few words for text"}
    assert len(matched) == 2


# --- The key ---

OPTIONS: list[dict[str, Any]] = [
    {},
    {"variant": "only"},
    {"variant": "or-later"},
    {"exclude": ["MIT"]},
    {"exclude": ["ISC"]},
    {"exclude": ["ISC", "MIT"]},
    {"hint": ["ISC"]},
    {"only_spdx": False},
    {"only_common": True},
    {"enable_popularity": True},
]


@pytest.mark.parametrize("popularity", [False, True])
def test_each_option_has_its_own_answer(
    path: Path, matched: list[str], popularity: bool
) -> None:
    """Asked in every order of two, with and without the cache alike."""
    plain = LicenseDetector(path, enable_popularity=popularity)
    expected = [plain.detect(BODY, **options) for options in OPTIONS]
    for one, two in itertools.permutations(range(len(OPTIONS)), 2):
        kept = LicenseDetector(path, enable_popularity=popularity, keep_answers=9)
        matched.clear()
        for i in (one, two, one, two):
            assert kept.detect(BODY, **OPTIONS[i]) == expected[i]
        same = popularity and {} in (OPTIONS[one], OPTIONS[two])
        same = same and {"enable_popularity": True} in (OPTIONS[one], OPTIONS[two])
        assert len(matched) == (1 if same else 2)


def test_popularity_may_be_set_later(path: Path, matched: list[str]) -> None:
    detector = LicenseDetector(path, keep_answers=2)
    detector.detect(BODY)
    detector.enable_popularity = True
    detector.detect(BODY)
    assert len(matched) == 2


def test_ids_are_keyed_in_any_collection(path: Path, matched: list[str]) -> None:
    detector = LicenseDetector(path, keep_answers=9)
    for given_ids in (["MIT", "ISC"], ("MIT", "ISC"), {"ISC", "MIT"}):
        assert detector.detect(BODY, exclude=given_ids) == []
    assert len(matched) == 2  # the set is sorted: ISC first


def test_a_set_of_ids_has_one_key() -> None:
    ids = [f"Id-{n}" for n in range(50)]
    keys = {
        answercache.TextMatch(lambda *_: [], "x", None, options).key()
        for options in (
            DetectOptions(exclude=set(ids)),
            DetectOptions(exclude=sorted(ids)),
        )
    }
    assert len(keys) == 1


def test_a_long_list_of_ids_is_kept_as_a_digest() -> None:
    options = DetectOptions(exclude=[f"Id-{n}" for n in range(10_000)])
    key = answercache.TextMatch(lambda *_: [], "x", None, options).key()
    assert len(repr(key)) < 500


def test_what_a_file_name_says_is_in_the_key(
    path: Path, tmp_path: Path, matched: list[str]
) -> None:
    detector = LicenseDetector(path, keep_answers=9)
    detector.detect(BODY)
    for name, count in (("a", 1), ("b", 1), ("LICENSE", 2), ("c.toml", 3)):
        for folder in ("x", "y"):  # the folder says nothing
            (tmp_path / folder).mkdir(exist_ok=True)
            file = tmp_path / folder / name
            file.write_text(BODY, encoding="utf-8")
            detector.detect(file_path=file)
        assert len(matched) == count, name


def test_a_changed_file_is_read(path: Path, tmp_path: Path) -> None:
    detector = LicenseDetector(path, keep_answers=9)
    file = tmp_path / "LICENSE"
    file.write_text(BODY, encoding="utf-8")
    assert detector.detect(file_path=file)
    file.write_text(GIBBERISH, encoding="utf-8")
    assert detector.detect(file_path=file) == []


def test_an_answer_that_names_no_texts_is_another(
    path: Path, matched: list[str]
) -> None:
    """``is_*()`` skips the names of the texts: ``detect()`` still has them."""
    detector = LicenseDetector(path, keep_answers=9)
    with skipped():
        detector.detect(BODY)
    detector.detect(BODY)
    assert detector.is_spdx(BODY) is True
    assert len(matched) == 2


def test_the_bar_of_the_warnings_is_in_the_key(path: Path, matched: list[str]) -> None:
    detector = LicenseDetector(path, keep_answers=9)
    with output_bar(1.1, True, 1):
        detector.detect(BODY)
    detector.detect(BODY)
    assert len(matched) == 2


# --- The database ---


def _restamp(path: Path, stamp: str) -> None:
    with writer(path) as conn:
        conn.execute(
            "UPDATE db_metadata SET value = ? WHERE key = 'last_update_datetime'",
            (stamp,),
        )
        conn.execute(
            "UPDATE db_metadata SET value = '9.98' WHERE key = 'license_list_version'"
        )


def test_an_update_ends_what_was_kept(path: Path) -> None:
    """Also where the file's stamp tells nothing (a coarse clock)."""
    detector = LicenseDetector(path, keep_answers=9)
    with mock.patch.object(answercache, "file_stamp", return_value=(1, 2, 3)):
        detector.detect(BODY)
        _restamp(path, "2030-01-01T00:00:00+00:00")
        found = detector.detect(BODY)
    assert found[0]["lists"][0]["version"] == "9.98"


def test_another_file_of_the_same_stamp_ends_it(
    path: Path, tmp_path: Path, matched: list[str]
) -> None:
    detector = LicenseDetector(path, keep_answers=9)
    detector.detect(BODY)
    copy = tmp_path / "copy.db"
    shutil.copyfile(path, copy)
    os.utime(copy, (1, 1))
    os.replace(copy, path)
    detector.detect(BODY)
    assert len(matched) == 2


def test_a_call_in_a_callers_block_keeps_nothing(
    path: Path, tmp_path: Path, matched: list[str]
) -> None:
    """There the file open may no longer be the one at the path."""
    detector = LicenseDetector(path, keep_answers=9)
    with detector.db.reading():
        old = detector.detect(BODY)[0]["lists"][0]["version"]
        copy = tmp_path / "copy.db"
        shutil.copyfile(path, copy)
        with writer(copy) as conn:  # the same last_update_datetime
            conn.execute(
                "UPDATE db_metadata SET value = '9.98'"
                " WHERE key = 'license_list_version'"
            )
        if os.name == "posix":  # Windows replaces no open file
            os.replace(copy, path)
        detector.detect(BODY)
    assert len(matched) == 2
    now = detector.detect(BODY)[0]["lists"][0]["version"]
    assert now == ("9.98" if os.name == "posix" else old)
    assert len(matched) == 3


def test_an_answer_an_update_crossed_is_not_kept(
    path: Path, matched: list[str]
) -> None:
    detector = LicenseDetector(path, keep_answers=9)
    real = LicenseDetector._public  # pylint: disable=protected-access

    def public(self: LicenseDetector, raw: Any) -> Any:
        if len(matched) == 1:
            _restamp(path, "2030-01-01T00:00:00+00:00")
        return real(self, raw)

    with mock.patch.object(LicenseDetector, "_public", public):
        assert detector.detect(BODY)[0]["lists"][0]["version"] == "9.98"
        assert len(matched) == 2  # the second run answered
        detector.detect(BODY)
        assert len(matched) == 3
        detector.detect(BODY)
    assert len(matched) == 3


def test_a_file_changed_during_the_call_keeps_nothing(
    path: Path, matched: list[str]
) -> None:
    detector = LicenseDetector(path, keep_answers=9)
    with mock.patch.object(answercache, "file_stamp", lambda _: (len(matched),)):
        detector.detect(BODY)  # before (0,), after (1,)
        matched.clear()
        detector.detect(BODY)  # before (0,) again
    assert len(matched) == 1


def test_an_update_before_the_match_keeps_nothing(
    path: Path, matched: list[str]
) -> None:
    """The build the key names is not the one the match read."""
    detector = LicenseDetector(path, keep_answers=9)
    real = one_build
    stamps = iter(["2030-01-01T00:00:00+00:00", "2031-01-01T00:00:00+00:00"])
    _restamp(path, "2029-01-01T00:00:00+00:00")

    def build(*args: Any) -> Any:
        _restamp(path, next(stamps))
        return real(*args)

    with (
        mock.patch.object(answercache, "file_stamp", return_value=(1,)),
        mock.patch.object(answercache, "one_build", build),
    ):
        detector.detect(BODY)
        _restamp(path, "2029-01-01T00:00:00+00:00")
        detector.detect(BODY)
    assert len(matched) == 2


def test_a_database_with_no_file_keeps_nothing(matched: list[str]) -> None:
    db_path, keep_alive = make_mit_db_path(
        "test_answer_cache", datetime.now(timezone.utc).isoformat()
    )
    detector = LicenseDetector(db_path, keep_answers=9)
    detector.detect(BODY)
    detector.detect(BODY)
    keep_alive.close()
    assert len(matched) == 2


# --- Warnings and errors ---


def test_a_kept_answer_gives_its_warnings_again(
    path: Path, matched: list[str], given: GivenWarnings
) -> None:
    detector = LicenseDetector(path, keep_answers=9)
    given.take()
    detector.detect(SHORT)
    first = [str(w) for w in given.take()]
    assert len(first) == 1
    detector.detect(SHORT)
    assert [str(w) for w in given.take()] == first
    assert len(matched) == 1
    assert said_by_default(lambda: detector.detect(SHORT)) == first


def test_a_kept_warning_names_the_caller(path: Path) -> None:
    detector = LicenseDetector(path, keep_answers=9)
    for _ in range(2):
        with pytest.warns(LicenseIdWarning) as record:
            detector.detect(SHORT)
        assert [w.filename for w in record] == [__file__]


def test_a_warning_made_an_error_is_raised_each_time(path: Path) -> None:
    detector = LicenseDetector(path, keep_answers=9)
    with warnings.catch_warnings():
        warnings.simplefilter("error", LicenseIdWarning)
        for _ in range(2):
            with pytest.raises(LicenseIdWarning):
                detector.detect(SHORT)
        warnings.simplefilter("ignore", LicenseIdWarning)
        detector.detect(SHORT)  # kept
        warnings.simplefilter("error", LicenseIdWarning)
        with pytest.raises(LicenseIdWarning):
            detector.detect(SHORT)


def test_a_warning_of_once_a_process_is_not_kept(
    path: Path, matched: list[str], given: GivenWarnings
) -> None:
    real = LicenseDetector._public  # pylint: disable=protected-access

    def public(self: LicenseDetector, raw: Any) -> Any:
        with warning.once():
            warning.warn("database", "build v99 newer")
        return real(self, raw)

    detector = LicenseDetector(path, keep_answers=9)
    with mock.patch.object(LicenseDetector, "_public", public):
        detector.detect(BODY)
        detector.detect(BODY)
    assert len(matched) == 2
    assert given.conditions() == {"build v99 newer"}


def test_a_call_that_raises_is_not_kept(path: Path) -> None:
    detector = LicenseDetector(path, keep_answers=9)
    broken = mock.patch.object(LicenseDetector, "_public", side_effect=KeyError("x"))
    with broken, pytest.raises(KeyError):
        detector.detect(BODY)
    assert detector.detect(BODY)[0]["expression"] == "MIT"
    for _ in range(2):  # the checks of a call come first
        with pytest.raises(InvalidInputError):
            detector.detect(BODY, license_id="MIT")


def test_a_declared_id_is_not_kept(path: Path) -> None:
    detector = LicenseDetector(path, keep_answers=9)
    with mock.patch.object(
        LicenseDetector,
        "_try_explicit_id_match",
        autospec=True,
        return_value=[],
    ) as read:
        detector.detect(license_id="MIT")
        detector.detect(license_id="MIT")
    assert read.call_count == 2


# --- The switch, and threads ---


@pytest.mark.parametrize("value", [True, "9", 1.0, None])
def test_keep_answers_is_an_int(path: Path, value: Any) -> None:
    with pytest.raises(TypeError, match="keep_answers must be int"):
        LicenseDetector(path, keep_answers=value)


def test_keep_answers_is_not_negative(path: Path) -> None:
    with pytest.raises(InvalidInputError) as raised:
        LicenseDetector(path, keep_answers=-1)
    assert str(raised.value) == "option: invalid: keep_answers: -1; use 0 or more"


def test_threads_share_the_answers(path: Path) -> None:
    detector = LicenseDetector(path, keep_answers=3)
    texts = [f"{BODY} {n}" for n in range(5)]
    plain = LicenseDetector(path)
    expected = {text: plain.detect(text) for text in texts}
    wrong: list[object] = []

    def ask(start: int) -> None:
        try:
            for i in range(20):
                text = texts[(start + i) % len(texts)]
                found = detector.detect(text)
                if found != expected[text]:
                    wrong.append(found)
                found.clear()
        except Exception as exc:  # reported in the test's own thread
            wrong.append(exc)

    threads = [threading.Thread(target=ask, args=(n,)) for n in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert not wrong
