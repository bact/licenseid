# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Made-up files of several licence texts (``several_texts``, built from the
long-text fixtures): a text answer stands only when its text comes first
(``licenseid.firsttext``), and a record of no answer names the texts found
(``TEXTS``, ``REASON=several texts``). On the long-text fixture database,
which holds the near neighbours of each text with their text."""
# pylint: disable=missing-function-docstring

import json
from typing import Any

import pytest
from click.testing import CliRunner
from conftest import GivenWarnings
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from long_text_db import DB_PATH, long_text_detector
from matcher_db import PROSE
from several_texts import Expected, several_text, several_text_cases
from template_texts import long_text

from licenseid.cli import cli
from licenseid.result import read_text_field

CASES = {case: (text, expected) for case, text, expected in several_text_cases()}


def _record(*args: str, text: str) -> tuple[int, dict[str, str]]:
    """The exit code and the fields of the first ``detect -v`` line."""
    long_text_detector()  # builds the shared database
    result = CliRunner().invoke(
        cli, ["--db", DB_PATH, "detect", *args, "-"], input=text
    )
    lines = result.stdout.splitlines()
    assert len(lines) >= 1, result.output
    fields = dict(field.split("=", 1) for field in lines[0].split("\t"))
    return result.exit_code, {k: read_text_field(v) for k, v in fields.items()}


def test_the_recipes_are_the_ten_cases() -> None:
    assert list(CASES) == [
        "apache-then-mit",
        "gpl3-then-mit",
        "mit-then-gpl3",
        "mit-then-apache",
        "numpy-like",
        "cpython-like",
        "or-file",
        "own-not-found",
        "one-text",
        "mpl-header-notice",
    ]
    assert all(len(case) <= 20 for case in CASES)  # short test IDs (Windows)


@pytest.mark.parametrize("case", list(CASES))
def test_detect_answers_only_when_the_answers_text_is_first(
    case: str, given: GivenWarnings
) -> None:
    text, expected = CASES[case]
    detector = long_text_detector()
    results = detector.detect(text=text)
    if expected.answer is None:
        if expected.reason == "several texts":  # the rule leaves no result
            assert not results, results[0]["expression"]
        else:
            assert results[0]["score"] < 0.85
        assert detector.texts(text) == (list(expected.texts) or None)
        return
    assert results[0]["expression"] == expected.answer
    assert results[0]["score"] >= 0.85
    assert results[0]["texts"] == list(expected.texts)
    # GPL-3.0's text states no variant: -only is a guess, said once.
    assert given.conditions() <= {"variant not stated"}


@pytest.mark.parametrize("case", list(CASES))
def test_the_record_names_the_texts_and_the_reason(case: str) -> None:
    text, expected = CASES[case]
    code, fields = _record("-v", text=text)
    _check_record(code, fields, expected)


def _check_record(code: int, fields: dict[str, Any], expected: Expected) -> None:
    assert code == (1 if expected.answer is None else 0)
    assert (fields["EXPRESSION"] or None) == expected.answer
    assert (fields["REASON"] or None) == expected.reason
    assert fields["TEXTS"] == " ".join(expected.texts)


@pytest.mark.terse_cli
@pytest.mark.parametrize("case", ["mit-then-gpl3", "gpl3-then-mit"])
def test_every_output_gives_one_answer(case: str, given: GivenWarnings) -> None:
    """The search runs where ``TEXTS`` is never printed too (the ``skipped``
    trap of item 67): terse ``detect``, ``--json``, ``is-osi`` and
    ``is_osi()`` agree with ``-v``."""
    text, expected = CASES[case]
    answer = expected.answer
    long_text_detector()  # builds the shared database
    runner = CliRunner()
    terse = runner.invoke(cli, ["--db", DB_PATH, "detect", "-"], input=text)
    assert terse.stdout.splitlines()[0] == (answer or "")
    as_json = runner.invoke(cli, ["--db", DB_PATH, "detect", "--json", "-"], input=text)
    record = json.loads(as_json.stdout.splitlines()[0])
    assert (record["expression"], record["reason"]) == (answer, expected.reason)
    assert record["texts"] == list(expected.texts)
    is_osi = runner.invoke(cli, ["--db", DB_PATH, "is-osi", "-"], input=text)
    assert is_osi.stdout.startswith(f"EXPRESSION={answer or ''}\t")
    flag = long_text_detector().is_osi(text=text)
    assert (flag is None) == (answer is None)
    assert given.conditions() <= {"variant not stated"}


def test_the_api_texts_function_names_each_group() -> None:
    """``LicenseDetector.texts``: the GPL-3.0 group by its ``-only`` form under
    ``auto`` and by its ``-or-later`` form under ``or-later``; under 40
    tokens, None."""
    detector = long_text_detector()
    text = several_text("mit-then-gpl3")
    assert detector.texts(text) == ["MIT", "GPL-3.0-only"]
    assert detector.texts(text, variant="or-later") == ["MIT", "GPL-3.0-or-later"]
    assert detector.texts(" ".join(text.split()[:20])) is None
    assert detector.texts("") is None


def test_mypy_extensions_shape_answers_its_text() -> None:
    """mypy_extensions' shape: a line naming the licence, ``= = = = =``, then
    the MIT text. Its top was a look-alike under 0.85 (OSSP, 0.70) while the
    FTS5 query of 0.9 missed MIT; the word grams find it (roadmap item 68)."""
    text = (
        "Example Project is licensed under the terms of the MIT license,"
        " reproduced below.\n\n= = = = =\n\n" + several_text("one-text")
    )
    code, fields = _record("-v", text=text)
    assert code == 0
    assert (fields["EXPRESSION"], fields["REASON"], fields["TEXTS"]) == (
        "MIT",
        "",
        "MIT",
    )


def test_a_record_below_the_threshold_names_the_text_it_holds() -> None:
    """Two longer texts with every twelfth word replaced, then a short
    verbatim one: the top is that text at about 0.24, with no floor (the
    changed texts share more of the input, ``firsttext.with_floor``), so no
    answer; the record still names the text the file holds (0.9.3 left it
    empty)."""

    def changed(license_id: str) -> str:
        words = long_text(license_id).split()
        return " ".join("zzz" if i % 12 == 11 else w for i, w in enumerate(words))

    last = "X11-no-permit-persons"
    text = "\n\n".join([changed("YPL-1.0"), changed("ZPL-1.1"), long_text(last)])
    code, fields = _record("-v", text=text)
    assert code == 1
    assert (fields["EXPRESSION"], fields["REASON"], fields["TEXTS"]) == (
        "",
        "below threshold",
        last,
    )
    as_json = CliRunner().invoke(
        cli, ["--db", DB_PATH, "detect", "--json", "-"], input=text
    )
    assert json.loads(as_json.stdout)["texts"] == [last]


def test_prose_then_the_text_answers_the_text() -> None:
    """Prose three times as long as the MIT text, then the text (a README
    with its licence at the end): MIT scored about 0.72, so no answer, before
    the first text found got a floor (roadmap item 82)."""
    text = PROSE * 4 + "\n\n" + several_text("one-text")
    code, fields = _record("-v", text=text)
    assert code == 0
    assert (fields["EXPRESSION"], fields["SCORE"], fields["TEXTS"]) == (
        "MIT",
        "1.0000",
        "MIT",
    )
    assert float(fields["SIMILARITY"]) < 0.75


def test_a_text_beside_an_mpl_notice_is_several_texts() -> None:
    """An MPL notice before the whole GPL-2.0 text: every candidate is held
    back (``markerfloor.notice_beside_texts``), and the one text found is
    beside another licence, not "no match" (roadmap item 89)."""
    notice = (
        "This Source Code Form is subject to the terms of the Mozilla Public\n"
        "License, v. 2.0. If a copy of the MPL was not distributed with this\n"
        "file, You can obtain one at http://mozilla.org/MPL/2.0/.\n\n"
    )
    code, fields = _record("-v", text=notice + long_text("GPL-2.0-only"))
    assert (code, fields["REASON"], fields["TEXTS"]) == (
        1,
        "several texts",
        "GPL-2.0-only",
    )


REAL = "tests/fixtures/real-files/python-dateutil-3.0.0-LICENSE"


def test_a_notice_beside_another_licence_text_is_no_answer() -> None:
    """python-dateutil's ``LICENSE``: an Apache-2.0 notice, then the whole
    BSD-3-Clause text. Read with no name, the notice's licence was the
    answer, half of what the file grants; the text found refuses it."""
    with open(REAL, encoding="utf-8") as handle:
        text = handle.read()
    code, record = _record(text=text)
    assert (code, record["EXPRESSION"], record["REASON"]) == (1, "", "several texts")
    assert record["TEXTS"] == "BSD-3-Clause"


@pytest.mark.parametrize(
    ("license_id", "part"),
    [
        ("SSH-OpenSSH", slice(0, 700)),
        ("Unlicense", slice(-900, None)),
        ("Linux-man-pages-copyleft", slice(0, 900)),
    ],
    ids=["openssh-head", "unlicense-tail", "man-pages-head"],
)
def test_a_part_of_a_text_that_holds_another_answers_its_own(
    license_id: str, part: slice
) -> None:
    """A fragment of a List text that holds another licence's text whole
    shares more grams with the input than that one: its own licence stands
    (``gramselect.guarded``)."""
    text = long_text(license_id)[part]
    top = long_text_detector().detect(text=text)[0]
    assert top["expression"] == license_id
    assert top["score"] >= 0.85
