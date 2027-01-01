# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Where the terms of a licence end for ``compare()``: at its last word that
may neither be left out nor be replaced. An appendix is no term, and nor is a
name behind a sentence of HPND that may be left out."""
# pylint: disable=missing-function-docstring,redefined-outer-name

import re

import pytest
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from template_texts import long_text, template_texts_db

from licenseid.detector import LicenseDetector

IDS = ("Apache-2.0", "BSD-2-Clause", "HPND", "MIT", "X11")
TERM = "Only Germans may use it."


@pytest.fixture(scope="module")
def detector(tmp_path_factory: pytest.TempPathFactory) -> LicenseDetector:
    """A detector on the real texts and templates of IDS."""
    folder = tmp_path_factory.mktemp("compare_end")
    return LicenseDetector(template_texts_db(folder, IDS))


def places(detector: LicenseDetector, text: str, license_id: str) -> set[str]:
    """The places of the runs of *text* that hold words of TERM."""
    result = detector.compare(text, license_id)
    assert result["status"] == "compared"
    found: set[str] = {
        r["place"] for r in result["runs"] or [] if "germans" in str(r).lower()
    }
    assert found
    return found


@pytest.mark.parametrize("term", [f"{TERM} ", f"\n\n{TERM}\n\n"], ids=["line", "par"])
def test_a_term_at_any_word_of_a_text_is_never_after_it(
    detector: LicenseDetector, term: str
) -> None:
    text = long_text("BSD-2-Clause").strip()
    for word in list(re.finditer(r"\S+", text))[1:]:
        at = word.start()
        found = places(detector, text[:at] + term + text[at:], "BSD-2-Clause")
        assert "after" not in found, text[at : at + 40]


@pytest.mark.parametrize("license_id", IDS)
def test_words_behind_a_text_are_after_it(
    detector: LicenseDetector, license_id: str
) -> None:
    text = long_text(license_id).strip()
    assert places(detector, f"{text}\n\n{TERM}\n", license_id) == {"after"}


@pytest.mark.parametrize("words", [TERM, f"Copyright 2024 Germans Ltd. {TERM}"])
def test_an_appendix_is_behind_the_terms(detector: LicenseDetector, words: str) -> None:
    """Words between the terms of Apache-2.0 and its appendix."""
    head, mark, rest = long_text("Apache-2.0").partition("APPENDIX")
    assert mark
    text = f"{head}\n\n{words}\n\n{mark}{rest}"
    assert places(detector, text, "Apache-2.0") == {"after"}


@pytest.mark.parametrize("term", [f"{TERM} ", f"\n\n{TERM}\n\n"], ids=["line", "par"])
def test_a_term_in_a_disclaimer_that_may_be_left_out(
    detector: LicenseDetector, term: str
) -> None:
    """HPND: words at any place of the disclaimer, the names in it too."""
    text = long_text("HPND").strip()
    words = list(re.finditer(r"\S+", text))
    first = text.index("and that the name")
    for word in [word for word in words if word.start() > first][:-3]:
        at = word.start()
        found = places(detector, text[:at] + term + text[at:], "HPND")
        assert found <= {"optional", "variable"}, text[at : at + 40]


def test_a_term_right_before_that_disclaimer_is_after_the_terms(
    detector: LicenseDetector,
) -> None:
    head, mark, rest = long_text("HPND").partition("and that the name")
    assert mark
    text = f"{head}\n\n{TERM}\n\n{mark}{rest}"
    assert places(detector, text, "HPND") == {"after"}


def test_a_notice_in_that_disclaimer_is_told_from_a_term(
    detector: LicenseDetector,
) -> None:
    notice = "Copyright (c) 2024 Jane Doe"
    head, mark, rest = long_text("HPND").partition("IN NO EVENT")
    assert mark
    text = f"{head}\n\n{notice}\n{TERM}\n\n{mark}{rest}"
    runs = detector.compare(text, "HPND")["runs"] or []
    assert [
        (run["place"], run["file_text"], run["copyright"])
        for run in runs
        if run["kind"] == "added"
    ] == [("optional", notice, True), ("optional", TERM.rstrip("."), False)]


def test_words_that_match_an_optional_part_by_chance_are_no_notice(
    detector: LicenseDetector,
) -> None:
    """A second X11 text on one line: its first words match the last lines of
    the first text, and its notice, as it is read, runs on into its terms."""
    text = " ".join(long_text("X11").split())
    first = text[: text.index("X Window System is a trademark")]
    terms = text[text.index("Permission is hereby") :].replace("to deal", "to play")
    text = f"{first} Copyright (c) 1998 Arnaud Le Hors {terms[:400]}"
    runs = detector.compare(text, "X11")["runs"] or []
    optional = [run for run in runs if run["place"] == "optional"]
    assert optional and not any(run["copyright"] for run in optional)


NAME_CLAUSE = re.compile(
    r", and that the name of .*?written prior permission", re.DOTALL
)
NO_CLAIM = re.compile(
    r"<copyright holder> makes no representations.*?warranty\.", re.DOTALL
)


@pytest.mark.parametrize(
    "left_out",
    [(), (NAME_CLAUSE,), (NO_CLAIM,), (NAME_CLAUSE, NO_CLAIM)],
    ids=["none", "name", "no-claim", "both"],
)
def test_a_sentence_that_may_be_left_out_makes_no_term_of_a_name(
    detector: LicenseDetector, left_out: tuple[re.Pattern[str], ...]
) -> None:
    """As the licence of Scintilla: the holder's name after the sentence left
    out is no word "inside", which a caller takes for a changed term."""
    text = long_text("HPND")
    for sentence in left_out:
        text, count = sentence.subn("", text)
        assert count == 1
    text = text.replace(" or <related entities>", "")
    text = text.replace("<copyright holder>", "JANE ROE").replace("<year>", "1998")
    result = detector.compare(text, "HPND")
    assert result["status"] == "compared"
    runs = result["runs"] or []
    assert {run["accepted"] for run in runs if run["kind"] == "filled"} == {True}
    added = [
        (run["place"], run["file_words"]) for run in runs if run["kind"] == "added"
    ]
    assert added == ([("after", "jane roe")] if left_out else [])
