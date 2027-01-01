# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Where the terms of a licence end for ``compare()``: words put inside them
are never ``after``, also where the template lets all of the rest be left out
or replaced, as the disclaimer of HPND. An appendix is no term."""
# pylint: disable=missing-function-docstring,redefined-outer-name

import re

import pytest
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from template_texts import long_text, template_texts_db

from licenseid.comparetypes import Place
from licenseid.detector import LicenseDetector
from licenseid.textruns import _goes_on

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


@pytest.mark.parametrize("license_id", ["BSD-2-Clause", "HPND", "MIT", "X11"])
@pytest.mark.parametrize("term", [f"{TERM} ", f"\n\n{TERM}\n\n"], ids=["line", "par"])
def test_a_term_at_any_word_of_a_text_is_never_after_it(
    detector: LicenseDetector, license_id: str, term: str
) -> None:
    """A word in the candidate of 0.11.3, and some before it, was "after"."""
    text = long_text(license_id).strip()
    for word in list(re.finditer(r"\S+", text))[1:]:
        at = word.start()
        found = places(detector, text[:at] + term + text[at:], license_id)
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


O: Place = "optional"
V: Place = "variable"


@pytest.mark.parametrize(
    ("tail", "words"),
    [
        ([], 0),
        ([O] * 3, 0),
        ([V] * 3, 3),  # a name that ends the text
        ([O, V], 0),
        ([V, O], 2),
        ([O] * 9 + [V, V, O], 12),
        ([O] * 10 + [V, V, O], 0),  # of an appendix
        ([O] * 3 + [V] + [O] * 40 + [V, O], 46),  # all names of the disclaimer
        ([O] * 3 + [V] + [O] * 40 + [V], 44),
    ],
)
def test_how_far_the_terms_go_on(tail: list[Place], words: int) -> None:
    assert _goes_on(tail) == words
