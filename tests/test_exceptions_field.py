# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``EXCEPTIONS`` (JSON ``exceptions``): the licence exceptions whose whole
text an input holds, in file order, a fact about the input beside any
answer. The texts are made up; the database is a real build of them
(``exception_texts``)."""
# pylint: disable=missing-function-docstring,redefined-outer-name

import contextlib
import json
import sqlite3
from pathlib import Path
from types import MappingProxyType
from typing import Any

import pytest
from click.testing import CliRunner
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from list_entries import exc_entry, lic_entry
from packaged_list import database_of
from sqlite_closing import committing
from texts_db import A

import licenseid
from licenseid import exceptiontexts, keptdetector
from licenseid.cli import cli
from licenseid.clidetect import _no_answer_reason
from licenseid.detector import LicenseDetector
from licenseid.errors import DatabaseNotReadyError
from licenseid.exceptiontexts import beside, held_exceptions, read_exceptions
from licenseid.normalize import normalize_text
from licenseid.spdxdata import SpdxData, to_bundle
from licenseid.textcorpus import TextCorpus
from licenseid.textnames import skipped
from licenseid.wholetexts import Found, TextSpan

pytestmark = pytest.mark.terse_cli


def _words(stem: str, count: int) -> str:
    return " ".join(f"{stem}{i} may link freely" for i in range(count // 4))


LONG = _words("hook", 80)  # holds SHORT whole, then more
SHORT = " ".join(LONG.split()[:48])
TWIN = _words("bridge", 60)
OTHER = _words("anchor", 60)
EXCEPTIONS = {
    "Long-exception": LONG,
    "Short-exception": SHORT,
    "Twin-B-exception": TWIN,
    "Twin-A-exception": TWIN,
    "Other-exception": OTHER,
}
FILLER = " ".join(f"note{i}" for i in range(40))
APART = f"{A}\n\n{FILLER}\n\n{LONG}"  # 40 words between: not beside


def _corpus() -> TextCorpus:
    return TextCorpus.of_texts(
        (ident, normalize_text(text)) for ident, text in EXCEPTIONS.items()
    )


def _held(text: str) -> list[str] | None:
    return held_exceptions(_corpus(), normalize_text(text))


# --- the search ---


def test_a_text_inside_a_longer_one_held_is_not_listed() -> None:
    assert _held(f"{A} {LONG}") == ["Long-exception"]


def test_the_shorter_text_alone_is_listed() -> None:
    assert _held(f"{FILLER} {SHORT} {FILLER}") == ["Short-exception"]


def test_every_id_of_one_text_is_listed_sorted() -> None:
    assert _held(f"{FILLER} {TWIN}") == ["Twin-A-exception", "Twin-B-exception"]


def test_the_ids_are_in_file_order() -> None:
    assert _held(f"{OTHER} {FILLER} {TWIN} {LONG}") == [
        "Other-exception",
        "Twin-A-exception",
        "Twin-B-exception",
        "Long-exception",
    ]


@pytest.mark.parametrize(
    "text",
    [A, " ".join(SHORT.split()[:39]), ""],
    ids=["no-exception", "under-40-words", "empty"],
)
def test_none_when_nothing_is_held(text: str) -> None:
    assert _held(text) is None


# --- detect() ---


@pytest.fixture
def db_path(tmp_path: Path) -> str:
    """A database of one licence, A-1.0, and the exceptions above."""
    data = SpdxData(
        version="9.99",
        release_date=None,
        licenses=(lic_entry("A-1.0", "A licence"),),
        exceptions=tuple(exc_entry(ident, ident) for ident in EXCEPTIONS),
        texts=MappingProxyType({"A-1.0": A}),
        exception_texts=MappingProxyType(EXCEPTIONS),
    )
    path = tmp_path / "licenses.db"
    database_of(to_bundle(data), path)
    return str(path)


def test_a_text_answer_lists_the_exception_and_never_joins_it(db_path: str) -> None:
    results = LicenseDetector(db_path).detect(text=APART)
    assert results
    assert {r["expression"] for r in results} == {"A-1.0"}
    assert all(r["exceptions"] == ["Long-exception"] for r in results)


def test_a_declared_value_keeps_its_answer_and_lists_the_exception(
    db_path: str,
) -> None:
    text = f"SPDX-License-Identifier: A-1.0\n\n{FILLER}\n{TWIN}\n"
    (result,) = LicenseDetector(db_path).detect(text=text)
    assert (result["expression"], result["method"]) == ("A-1.0", "tag")
    assert result["exceptions"] == ["Twin-A-exception", "Twin-B-exception"]


def test_a_declared_id_and_a_text_without_one_have_none(db_path: str) -> None:
    detector = LicenseDetector(db_path)
    assert detector.detect(license_id="A-1.0")[0]["exceptions"] is None
    assert detector.detect(text=A)[0]["exceptions"] is None


def test_exceptions_reads_an_input_with_no_answer(
    db_path: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    detector = LicenseDetector(db_path)
    path = tmp_path / "NOTICE"
    path.write_text(f"{FILLER} {OTHER}", encoding="utf-8")
    assert detector.detect(file_path=path) == []
    assert read_exceptions(detector.db, file_path=path) == ["Other-exception"]
    assert read_exceptions(detector.db, "") is None
    assert licenseid.exceptions is keptdetector.exceptions
    assert "exceptions" in licenseid.__all__
    monkeypatch.setattr(keptdetector, "_detector", lambda: detector)
    assert licenseid.exceptions(f"{FILLER} {OTHER}") == ["Other-exception"]


def test_no_search_where_nothing_prints_it(
    db_path: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    real = exceptiontexts.held_exceptions

    def held(corpus: TextCorpus, text: str) -> list[str] | None:
        calls.append(text)
        return real(corpus, text)

    monkeypatch.setattr(exceptiontexts, "held_exceptions", held)
    with skipped():
        results = LicenseDetector(db_path).detect(text=APART)
    assert results[0]["exceptions"] is None
    assert not calls
    assert not LicenseDetector(db_path).detect(text=f"{FILLER} {OTHER}")
    assert not calls  # no result to carry it: read_exceptions() searches


def test_a_row_that_is_not_text_is_an_empty_database(db_path: str) -> None:
    with committing(db_path) as conn:
        conn.execute("UPDATE exception_texts SET search_text = NULL WHERE text_id = 1")
    with pytest.raises(DatabaseNotReadyError, match="^database: empty: "):
        LicenseDetector(db_path).detect(text=APART)


def test_the_corpus_is_built_once_per_database(
    db_path: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    builds: list[int] = []
    real = TextCorpus.of_texts

    def counted(_: type[TextCorpus], rows: Any) -> TextCorpus:
        builds.append(1)
        return real(rows)

    monkeypatch.setattr(TextCorpus, "of_texts", classmethod(counted))
    detector = LicenseDetector(db_path)
    for _ in range(3):
        detector.detect(text=APART)
    assert len(builds) == 1


def test_a_rebuild_drops_the_corpus(db_path: str) -> None:
    """A new stamp, from another process's update, drops the corpus that
    one detector kept."""
    detector = LicenseDetector(db_path)
    text = f"{FILLER} {OTHER}"
    assert read_exceptions(detector.db, text) == ["Other-exception"]
    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        conn.execute(
            "UPDATE exception_texts SET search_text = ?"
            " WHERE exception_id = 'Other-exception'",
            (normalize_text(f"{LONG} and more"),),
        )
        conn.execute(
            "UPDATE db_metadata SET value = '2030-01-01T00:00:00Z'"
            " WHERE key = 'last_update_datetime'"
        )
        conn.commit()
    assert read_exceptions(detector.db, text) is None


# --- the CLI ---


def _run(db_path: str, *args: str) -> Any:
    return CliRunner().invoke(cli, ["--db", db_path, "detect", *args])


def _fields(line: str) -> dict[str, str]:
    return dict(field.split("=", 1) for field in line.split("\t"))


def test_the_record_lists_them_before_the_texts(db_path: str) -> None:
    result = _run(db_path, "-v", "--text", APART)
    assert result.exit_code == 0, result.output
    line = result.stdout.splitlines()[0]
    assert line.split("\t")[-2:][0] == "EXCEPTIONS=Long-exception"
    assert line.split("\t")[-1].startswith("TEXTS=")


def test_a_record_of_no_answer_lists_them(db_path: str) -> None:
    text = f"{FILLER} {OTHER}"
    result = _run(db_path, "-v", "--text", text)
    assert result.exit_code == 1
    fields = _fields(result.stdout.splitlines()[0])
    assert (fields["EXPRESSION"], fields["REASON"]) == ("", "no match")
    assert fields["EXCEPTIONS"] == "Other-exception"
    result = _run(db_path, "--json", "--text", text)
    assert json.loads(result.stdout)["exceptions"] == ["Other-exception"]


def test_the_terse_output_prints_the_expression_alone(db_path: str) -> None:
    result = _run(db_path, "--text", APART)
    assert result.stdout == "A-1.0\n"


# --- D3: an exception text right beside the answered text ---


def _gap(count: int) -> str:
    return " ".join(f"gap{i}" for i in range(count))


@pytest.mark.parametrize(
    ("span", "expected"),
    [
        ((100, 150), True),  # right after
        ((110, 150), True),  # 10 words between
        ((111, 150), False),  # 11
        ((0, 40), True),  # 10 words before
        ((0, 39), False),  # 11 before
        ((95, 120), True),  # overlapping the end
        ((60, 90), False),  # inside the text: part of it
        ((350, 400), False),  # beside a later copy only
    ],
    ids=[
        "after",
        "10-after",
        "11-after",
        "10-before",
        "11-before",
        "overlap",
        "in",
        "copy",
    ],
)
def test_beside_reads_the_words_between(span: tuple[int, int], expected: bool) -> None:
    spans = (TextSpan(50, 100, "A-1.0"), TextSpan(300, 350, "A-1.0"))
    texts = Found(["A-1.0", "B-1.0"], "A-1.0", 1.0, spans)
    assert beside(texts, "A-1.0", [TextSpan(*span, "E")]) is expected
    assert not beside(texts, "B-1.0", [TextSpan(*span, "E")])  # another text's


@pytest.mark.parametrize(
    "text",
    [
        f"{A}\n\n{LONG}",
        f"{SHORT}\n\n{_gap(10)}\n\n{A}",
        f"{A}\n{_gap(10)}\n{LONG}",
    ],
    ids=["after", "heading-before", "10-words-after"],
)
def test_a_text_answer_beside_an_exception_text_is_none(
    db_path: str, text: str
) -> None:
    detector = LicenseDetector(db_path)
    assert detector.detect(text=text) == []
    with skipped():  # terse output, is-*: the same answer
        assert detector.detect(text=text) == []


def test_only_the_first_copy_of_the_text_counts(db_path: str) -> None:
    text = f"{A}\n\n{FILLER}\n\n{A}\n\n{LONG}"
    (result, *_) = LicenseDetector(db_path).detect(text=text)
    assert result["expression"] == "A-1.0"


def test_eleven_words_between_keep_the_answer(db_path: str) -> None:
    (result, *_) = LicenseDetector(db_path).detect(text=f"{A}\n{_gap(11)}\n{LONG}")
    assert (result["expression"], result["exceptions"]) == ("A-1.0", ["Long-exception"])


def test_a_declared_value_beside_an_exception_text_stands(db_path: str) -> None:
    text = f"SPDX-License-Identifier: A-1.0\n\n{A}\n\n{LONG}\n"
    (result,) = LicenseDetector(db_path).detect(text=text)
    assert (result["expression"], result["method"]) == ("A-1.0", "tag")


@pytest.mark.parametrize(
    ("texts", "is_beside", "reason"),
    [
        (["A-1.0", "B-1.0"], True, "exception text"),  # read before several
        (["A-1.0", "B-1.0"], False, "several texts"),
        (["A-1.0"], False, "several texts"),
        (None, True, "no match"),  # no text: beside is not asked
    ],
)
def test_the_reason_of_no_result(
    texts: list[str] | None, is_beside: bool, reason: str
) -> None:
    assert _no_answer_reason([], 0.85, texts, lambda: is_beside) == reason


@pytest.mark.parametrize(
    ("texts", "reason"),
    [(None, "several licenses fit"), (["A-1.0"], "several texts")],  # TEXTS says it
)
def test_the_reason_of_a_tie(texts: list[str] | None, reason: str) -> None:
    assert _no_answer_reason([], 0.85, texts, lambda: False, tied=True) == reason


def test_the_record_says_exception_text(db_path: str) -> None:
    text = f"{A}\n\n{LONG}"
    result = _run(db_path, "--text", text)
    assert (result.exit_code, result.stdout) == (1, "\n")
    result = _run(db_path, "-v", "--text", text)
    fields = _fields(result.stdout.splitlines()[0])
    assert (fields["REASON"], fields["EXCEPTIONS"], fields["TEXTS"]) == (
        "exception text",
        "Long-exception",
        "A-1.0",
    )
    assert json.loads(_run(db_path, "--json", "--text", text).stdout)["reason"] == (
        "exception text"
    )
