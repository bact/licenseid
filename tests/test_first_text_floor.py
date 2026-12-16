# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The first whole text of a file scores at least as its span fits
(``firsttext.with_floor``, roadmap item 82): a licence file that holds more
than its own text (mdurl's: the MIT text, then a second grant) answers that
text, though its similarity, measured on the whole file, is low.

The rule on a made-up search first (``textcandidates.found_texts`` replaced),
then through ``detect()`` and the CLI. The MIT database holds the near
texts of the MIT family, the long-text one the texts of the other cases:
without the neighbours a test passes whatever the code does."""
# pylint: disable=missing-function-docstring,redefined-outer-name

import json
from collections.abc import Generator
from typing import Any

import pytest
from click.testing import CliRunner
from conftest import GivenWarnings
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from long_text_db import long_text_detector
from several_texts import several_text
from template_texts import long_text, template_texts_db
from test_whole_text_first import MIT_FAMILY, MIT_FILE
from test_wholetexts import AUTHOR, FILLED, HOLDERS, NOTICE, corpus_of, fake
from texts_db import GPL, A, texts_database

from licenseid import firsttext, textcandidates
from licenseid.cli import cli
from licenseid.detector import LicenseDetector
from licenseid.normalize import normalize_text
from licenseid.retrieval import text_candidates
from licenseid.wholetexts import Found, found_texts

# A second grant, as a licence file has it after the project's own text: no
# List text, and longer than the MIT text.
SECOND = " ".join(
    f"Portions{i} of this package derive from another project{i} and are "
    f"provided under the terms that follow in this section{i}."
    for i in range(14)
)
# A-1.0's text and more words, and the GPL text and more (``texts_db``).
A_AND_MORE = normalize_text(A) + " and more words"
GPL_AND_MORE = normalize_text(GPL) + " and more words"


@pytest.fixture
def db_path() -> Generator[str, None, None]:
    yield from texts_database("test_first_text_floor")


def _row(license_id: str, score: float, **changes: Any) -> Any:
    row = {"license_id": license_id, "method": "text", "exact": False}
    return {**row, "score": score, "similarity": 0.5, "coverage": 2.0, **changes}


def _floor(
    monkeypatch: pytest.MonkeyPatch,
    db_path: str,
    ranked: list[Any],
    found: Found | None,
    given: str | tuple[str, tuple[str, ...]] = A_AND_MORE,
) -> tuple[list[tuple[str, float]], list[str]]:
    """The IDs and scores ``with_floor`` gives *ranked* when the search
    finds *found*, and the answers the search was asked for. *given* is the
    normalised input, or it and the licences the input's markers name."""
    norm_input, named = (given, ()) if isinstance(given, str) else given
    asked: list[str] = []

    def search(_text: str, _corpus: object, answer_id: str) -> Found | None:
        asked.append(answer_id)
        return found

    monkeypatch.setattr(textcandidates, "found_texts", search)
    detector = LicenseDetector(db_path)
    with detector.db.reading():
        texts = text_candidates(detector.db, norm_input, norm_input)
        marks: Any = [{"license_id": license_id} for license_id in named]
        stated = firsttext.Stated(marks)
        out = firsttext.with_floor(ranked, texts, detector.markers, False, stated)
    return [(m["license_id"], m["score"]) for m in out], asked


# -- The rule ------------------------------------------------------------------


def test_the_first_text_scores_at_least_its_fit(
    monkeypatch: pytest.MonkeyPatch, db_path: str
) -> None:
    ranked = [_row("A-1.0", 0.6730), _row("B-1.0", 0.6)]
    found = Found(["A-1.0"], "A-1.0", 0.97)
    rows, asked = _floor(monkeypatch, db_path, ranked, found)
    assert rows == [("A-1.0", 0.97), ("B-1.0", 0.6)]
    assert asked == ["A-1.0"]
    # Measured on the whole input: the floor leaves them.
    assert (ranked[0]["similarity"], ranked[0]["coverage"]) == (0.5, 2.0)


@pytest.mark.parametrize(
    ("score", "fit", "expected"),
    [(0.9197, 0.97, 0.97), (0.97, 0.97, 0.97), (0.98, 0.97, 0.98), (1.04, 1.0, 1.04)],
    ids=["under", "equal", "above", "raw-above-1"],
)
def test_a_floor_never_lowers_a_score(
    monkeypatch: pytest.MonkeyPatch,
    db_path: str,
    score: float,
    fit: float,
    expected: float,
) -> None:
    found = Found(["A-1.0"], "A-1.0", fit)
    rows, _ = _floor(monkeypatch, db_path, [_row("A-1.0", score)], found)
    assert rows == [("A-1.0", expected)]


def test_the_first_of_several_texts_gets_the_floor(
    monkeypatch: pytest.MonkeyPatch, db_path: str
) -> None:
    ranked = [_row("A-1.0", 0.3554), _row("GPL-3.0-only", 0.3167)]
    found = Found(["A-1.0", "GPL-3.0-only"], "A-1.0", 1.0)
    rows, _ = _floor(monkeypatch, db_path, ranked, found)
    assert rows == [("A-1.0", 1.0), ("GPL-3.0-only", 0.3167)]


def test_a_top_that_is_not_the_first_text_gets_none(
    monkeypatch: pytest.MonkeyPatch, db_path: str
) -> None:
    """Neither the top nor the first text is lifted: ``settle_texts`` then
    refuses the top, as before."""
    ranked = [_row("A-1.0", 0.7), _row("GPL-3.0-only", 0.6)]
    found = Found(["GPL-3.0-only", "A-1.0"], "GPL-3.0-only", 1.0)
    rows, _ = _floor(monkeypatch, db_path, ranked, found, GPL_AND_MORE)
    assert rows == [("A-1.0", 0.7), ("GPL-3.0-only", 0.6)]


@pytest.mark.parametrize(
    "top",
    [
        _row("A-1.0", 0.7, method="name"),
        _row("A-1.0", 0.7, method="tag"),
        _row("A-1.0", 0.7, exact=True),
    ],
    ids=["name", "tag", "exact"],
)
def test_only_an_inexact_text_top_is_searched(
    monkeypatch: pytest.MonkeyPatch, db_path: str, top: Any
) -> None:
    found = Found(["A-1.0"], "A-1.0", 1.0)
    rows, asked = _floor(monkeypatch, db_path, [top], found)
    assert rows == [("A-1.0", 0.7)] and not asked


def test_nothing_found_and_no_result_change_nothing(
    monkeypatch: pytest.MonkeyPatch, db_path: str
) -> None:
    assert _floor(monkeypatch, db_path, [_row("A-1.0", 0.7)], None)[0] == [
        ("A-1.0", 0.7)
    ]
    found = Found(["A-1.0"], "A-1.0", 1.0)
    assert _floor(monkeypatch, db_path, [], found) == ([], [])


def test_a_search_with_no_fit_gives_no_floor(
    monkeypatch: pytest.MonkeyPatch, db_path: str
) -> None:
    found = Found(["A-1.0"], "A-1.0")
    rows, _ = _floor(monkeypatch, db_path, [_row("A-1.0", 0.7)], found)
    assert rows == [("A-1.0", 0.7)]


def test_every_licence_of_the_text_gets_the_floor(
    monkeypatch: pytest.MonkeyPatch, db_path: str
) -> None:
    """The twins share the text: all are lifted by what the top gains
    (0.36), so they keep their order and rank above a row that stood
    between them; a deprecated ID is its replacement's text."""
    ranked = [
        _row("GPL-3.0-only", 0.6),
        _row("A-1.0", 0.595),
        _row("GPL-3.0-or-later", 0.59),
        _row("GPL-3.0", 0.58, is_deprecated=True),
    ]
    found = Found(["GPL-3.0-only"], "GPL-3.0-only", 0.96)
    rows, asked = _floor(monkeypatch, db_path, ranked, found, GPL_AND_MORE)
    assert [(license_id, round(score, 4)) for license_id, score in rows] == [
        ("GPL-3.0-only", 0.96),
        ("GPL-3.0-or-later", 0.95),
        ("GPL-3.0", 0.94),
        ("A-1.0", 0.595),
    ]
    assert asked == ["GPL-3.0-only"]


def test_a_row_of_the_text_above_the_fit_keeps_its_score(
    monkeypatch: pytest.MonkeyPatch, db_path: str
) -> None:
    """A deprecated ID ranks under its twin by its penalty, so it can score
    above a top that gets the floor: it is not lowered to the fit."""
    ranked = [
        _row("GPL-3.0-only", 0.6),
        _row("GPL-3.0", 0.62, is_deprecated=True),
    ]
    found = Found(["GPL-3.0-only"], "GPL-3.0-only", 0.61)
    rows, _ = _floor(monkeypatch, db_path, ranked, found, GPL_AND_MORE)
    assert rows == [("GPL-3.0-only", 0.61), ("GPL-3.0", 0.62)]


def test_a_deprecated_top_gets_the_floor_of_its_text(
    monkeypatch: pytest.MonkeyPatch, db_path: str
) -> None:
    found = Found(["GPL-3.0-only"], "GPL-3.0-only", 1.0)
    ranked = [_row("GPL-3.0", 0.7, is_deprecated=True)]
    rows, asked = _floor(monkeypatch, db_path, ranked, found, GPL_AND_MORE)
    assert rows == [("GPL-3.0", 1.0)] and asked == ["GPL-3.0-only"]


def test_no_floor_where_another_text_shares_more_of_the_input(
    monkeypatch: pytest.MonkeyPatch, db_path: str
) -> None:
    """The guard of the narrowing (``gramselect.guarded``): the input is
    A-1.0's text and a few words of the GPL's, so A-1.0 shares more than 1.1
    times the grams the GPL text shares. A search that names the GPL text
    there is a text inside a fragment of a longer one: no floor. On the GPL
    text itself the same search gives it."""
    found = Found(["GPL-3.0-only"], "GPL-3.0-only", 1.0)
    mostly_a = normalize_text(A) + " " + " ".join(normalize_text(GPL).split()[:8])
    ranked = [_row("GPL-3.0-only", 0.7)]
    assert _floor(monkeypatch, db_path, ranked, found, mostly_a)[0] == [
        ("GPL-3.0-only", 0.7)
    ]
    ranked = [_row("GPL-3.0-only", 0.7)]
    assert _floor(monkeypatch, db_path, ranked, found, GPL_AND_MORE)[0] == [
        ("GPL-3.0-only", 1.0)
    ]


@pytest.mark.parametrize(
    ("named", "score"),
    [
        ((), 1.0),
        (("GPL-3.0-only",), 1.0),
        (("gpl-3.0-or-later",), 1.0),  # its twin, case folded
        (("GPL-3.0",), 1.0),  # the deprecated ID of the text
        (("GPL-3.0-only WITH GCC-exception-3.1",), 1.0),
        (("A-1.0",), 0.7),
        (("GPL-3.0-only", "A-1.0"), 0.7),
        (("GPL-3.0-only OR A-1.0",), 0.7),
    ],
    ids=["none", "same", "twin", "deprecated", "with", "other", "both", "compound"],
)
def test_no_floor_where_the_input_names_another_licence(
    monkeypatch: pytest.MonkeyPatch, db_path: str, named: tuple[str, ...], score: float
) -> None:
    """A notice or a ``License:`` line of another licence beside the text:
    the text does not answer for the file."""
    found = Found(["GPL-3.0-only"], "GPL-3.0-only", 1.0)
    ranked = [_row("GPL-3.0-only", 0.7)]
    rows, _ = _floor(monkeypatch, db_path, ranked, found, (GPL_AND_MORE, named))
    assert rows == [("GPL-3.0-only", score)]


# -- The fit the search gives ----------------------------------------------------


def test_the_search_gives_the_fit_of_the_first_span() -> None:
    """A verbatim first text fits at 1; one with a word changed fits under 1
    and at 0.95 or more (``textlocate.MIN_SIMILARITY``); the fit is the first
    text's, not a later one's."""
    detector = long_text_detector()
    mit, zlib = long_text("MIT"), long_text("Zlib")
    changed = mit.replace("free of charge", "free of fee")
    assert changed != mit and zlib.replace("freely", "widely") != zlib

    def found(text: str) -> Found | None:
        norm = normalize_text(text)
        with detector.db.reading():
            texts = text_candidates(detector.db, norm, norm)
            return found_texts(norm, texts.corpus(), "")

    exact, near, later, copies = (
        found(f"{mit}\n\n{SECOND}"),
        found(f"{changed}\n\n{SECOND}"),
        found(f"{mit}\n\n{SECOND}\n\n{zlib.replace('freely', 'widely')}"),
        found(f"{changed}\n\n{SECOND}\n\n{mit}"),
    )
    assert exact is not None and (exact.rows, exact.fit) == (["MIT"], 1.0)
    assert near is not None and near.rows == ["MIT"] and 0.95 <= near.fit < 1.0
    assert later is not None and (later.rows, later.fit) == (["MIT", "Zlib"], 1.0)
    # Two copies, the changed one first: its fit, not the better one's.
    assert copies is not None and (copies.rows, copies.fit) == (["MIT"], near.fit)


def test_a_span_that_names_nothing_before_the_first_text_gives_no_fit() -> None:
    """Two look-alikes fit one span about as well, so it names neither
    (``textdoubt``): a text the search cannot name comes before the text
    found, which is then not known to be the first. After it, the fit."""
    later = fake(1)
    corpus = corpus_of({"P": HOLDERS, "Q": AUTHOR, "A": later})
    first = found_texts(f"{FILLED} {NOTICE} {later}", corpus, "")
    assert first is not None and first[:3] == (["A"], "A", 0.0)
    second = found_texts(f"{later} {NOTICE} {FILLED}", corpus, "")
    assert second is not None and second[:3] == (["A"], "A", 1.0)


# -- Through detect() ----------------------------------------------------------


@pytest.fixture(scope="module", name="mit_detector")
def _mit_detector(
    tmp_path_factory: pytest.TempPathFactory,
) -> Generator[LicenseDetector, None, None]:
    path = template_texts_db(tmp_path_factory.mktemp("mit_floor"), MIT_FAMILY)
    yield LicenseDetector(path)


def test_a_file_of_the_mit_text_and_a_second_grant_answers_mit(
    mit_detector: LicenseDetector, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The mdurl kind: without the floor the same row scores under 0.85."""
    text = f"{MIT_FILE}\n\n{SECOND}"
    results = mit_detector.detect(text)
    assert [r["expression"] for r in results] == ["MIT"]
    top = results[0]
    assert (top["score"], top["exact"], top["method"]) == (1.0, False, "text")
    assert top["similarity"] == pytest.approx(0.5328, abs=0.0001)
    assert (top["coverage"], top["texts"]) == (1.0, ["MIT"])
    monkeypatch.setattr("licenseid.detector.with_floor", lambda ranked, *_: ranked)
    before = mit_detector.detect(text)[0]
    assert before["expression"] == "MIT" and before["score"] < 0.6


def test_the_first_of_two_texts_answers() -> None:
    """The sympy kind: the project's text, more words, then a bundled text."""
    text = f"{long_text('ISC')}\n\n{SECOND}\n\n{long_text('Zlib')}"
    results = long_text_detector().detect(text)
    top = results[0]
    assert (top["expression"], top["score"]) == ("ISC", 1.0)
    assert top["similarity"] is not None and top["similarity"] < 0.5
    assert top["texts"] == ["ISC", "Zlib"]
    assert all(r["score"] < 0.5 for r in results[1:])


@pytest.mark.parametrize(
    ("lead", "answers"),
    [
        ("License: MIT", True),
        ("Licensed under the MIT license.", True),
        ("License: BSD-3-Clause", False),
        ("Licensed under the ISC license.", False),
    ],
    ids=["tag-same", "prose-same", "tag-other", "prose-other"],
)
def test_a_text_beside_a_line_naming_another_licence_gets_no_floor(
    lead: str, answers: bool
) -> None:
    """The line names the text's own licence: an answer. Another one: the
    row keeps its score, about 0.6."""
    text = f"{lead}\n\n{long_text('MIT')}\n\n{SECOND}"
    top = long_text_detector().detect(text)[0]
    assert (top["expression"], top["texts"]) == ("MIT", ["MIT"])
    assert (top["score"] >= 0.85) is answers
    assert answers or top["score"] < 0.65


def test_a_text_in_the_middle_of_a_long_file_answers() -> None:
    """Known, and chosen: the first text found need not start the file. A
    document that quotes one List text whole answers it."""
    text = f"{SECOND * 30}\n\n{long_text('MIT')}\n\n{SECOND * 30}"
    top = long_text_detector().detect(text)[0]
    assert (top["expression"], top["score"]) == ("MIT", 1.0)
    assert top["similarity"] is not None and top["similarity"] < 0.05


@pytest.mark.parametrize("options", [{"exclude": ["MIT"]}, {"only_common": True}])
def test_a_filter_that_takes_the_first_text_out_leaves_no_answer(
    mit_detector: LicenseDetector, options: Any
) -> None:
    """No look-alike of the text gets its floor (``only_common``: the
    made-up database marks no licence common)."""
    text = f"{MIT_FILE}\n\n{SECOND}"
    assert not mit_detector.detect(text, **options)
    assert mit_detector.texts(text) == ["MIT"]


def test_a_text_that_does_not_come_first_still_gives_no_answer() -> None:
    """The pytype kind: a vendored MIT text, then the Apache-2.0 text. The
    top is not the first text: no floor, and ``settle_texts`` refuses it."""
    assert not long_text_detector().detect(several_text("mit-then-apache"))


def test_a_notice_with_no_text_found_gets_no_floor() -> None:
    top = long_text_detector().detect(several_text("mpl-header-notice"))[0]
    assert top["expression"].startswith("MPL-2.0") and top["texts"] is None
    assert top["score"] == pytest.approx(0.7418, abs=0.0001)


def test_a_text_after_longer_changed_texts_gets_no_floor() -> None:
    """Two longer texts with every twelfth word replaced, which the search
    does not find, then a short verbatim one: the only text found is not the
    file's first, and the changed ones share more of the input. The guard
    keeps the floor away; without it the row would score 1."""
    detector = long_text_detector()

    def changed(license_id: str) -> str:
        words = long_text(license_id).split()
        return " ".join("zzz" if i % 12 == 11 else w for i, w in enumerate(words))

    last = "X11-no-permit-persons"
    text = "\n\n".join([changed("YPL-1.0"), changed("ZPL-1.1"), long_text(last)])
    top = detector.detect(text)[0]
    assert (top["expression"], top["texts"]) == (last, [last])
    assert top["score"] < 0.3


def test_a_gpl_text_and_more_answers_with_the_warning_of_a_guess(
    given: GivenWarnings,
) -> None:
    """The floor comes before the variant is settled, so the guess of an
    answer is said, as for any text answer."""
    text = f"{long_text('GPL-3.0-only')}\n\n{SECOND * 12}"
    results = long_text_detector().detect(text)
    assert [(r["expression"], r["score"]) for r in results[:2]] == [
        ("GPL-3.0-only", 1.0),
        # Under its twin as before the floor (0.9736 with a 0.88 notice).
        ("GPL-3.0-or-later", 0.973),
    ]
    assert results[0]["similarity"] is not None and results[0]["similarity"] < 0.85
    assert [str(w) for w in given.take()] == [
        "input: variant not stated: GPL-3.0; using GPL-3.0-only"
    ]


# -- The CLI -------------------------------------------------------------------


def test_the_cli_prints_an_answer_and_no_reason(mit_detector: LicenseDetector) -> None:
    text = f"{MIT_FILE}\n\n{SECOND}"
    args = ["--db", str(mit_detector.db.db_path), "detect", "--top", "1", "--text"]
    result = CliRunner().invoke(cli, [*args, text])
    assert result.exit_code == 0
    fields = dict(f.split("=", 1) for f in result.stdout.rstrip("\n").split("\t"))
    assert (fields["EXPRESSION"], fields["SCORE"]) == ("MIT", "1.0000")
    assert (fields["SIMILARITY"], fields["COVERAGE"]) == ("0.5328", "1.0000")
    assert (fields["EXACT"], fields["REASON"], fields["TEXTS"]) == ("false", "", "MIT")


@pytest.mark.terse_cli
def test_every_output_gives_the_answer(mit_detector: LicenseDetector) -> None:
    """Terse ``detect``, ``--json`` and a predicate read the same result."""
    text = f"{MIT_FILE}\n\n{SECOND}"
    db = ["--db", str(mit_detector.db.db_path)]
    terse = CliRunner().invoke(cli, [*db, "detect", "--text", text])
    assert (terse.exit_code, terse.stdout) == (0, "MIT\n")
    as_json = CliRunner().invoke(cli, [*db, "detect", "--json", "--text", text])
    row = json.loads(as_json.stdout.splitlines()[0])
    assert (row["expression"], row["score"], row["exact"]) == ("MIT", 1, False)
    assert CliRunner().invoke(cli, [*db, "is-spdx", "--text", text]).exit_code == 0
