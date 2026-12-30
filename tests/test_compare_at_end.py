# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``compare()`` of a text that ends in a replaceable part, as the holder's
name of BSD-2-Clause-Views: no word of the licence follows to end it."""
# pylint: disable=redefined-outer-name

import pytest
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from template_texts import long_text, template_texts_db

from licenseid.detector import LicenseDetector

VIEWS = "BSD-2-Clause-Views"
OWN = {VIEWS: "the copyright holders or contributors", "MIT": "software"}
Brief = tuple[str, str, str | None, str | None]


@pytest.fixture(scope="module")
def detector(tmp_path_factory: pytest.TempPathFactory) -> LicenseDetector:
    """A detector on the real texts and templates of the two licences."""
    folder = tmp_path_factory.mktemp("compare_at_end")
    return LicenseDetector(template_texts_db(folder, tuple(OWN)))


def runs_at_end(detector: LicenseDetector, license_id: str, end: str) -> list[Brief]:
    """The runs of the List text with *end* for its last, replaceable words."""
    text = long_text(license_id).rstrip().rstrip(".")
    own = OWN[license_id]
    assert text.lower().endswith(own)
    result = detector.compare(text[: -len(own)] + end, license_id)
    assert result["runs"] is not None
    return [
        (run["kind"], run["place"], run["file_words"], run["license_text"])
        for run in result["runs"]
    ]


def filled(words: str, license_id: str = VIEWS) -> Brief:
    """The run of *words* in the last part of *license_id*."""
    return "filled", "variable", words, OWN[license_id]


def after(words: str) -> Brief:
    """The run of *words* behind the licence."""
    return "added", "after", words, None


@pytest.mark.parametrize(
    ("end", "runs"),
    [
        ("Vincent Driessen.", [filled("vincent driessen")]),
        ("Vincent Driessen", [filled("vincent driessen")]),
        # Some of the List's words are in the name.
        ("the FreeBSD Project.", [filled("the freebsd project")]),
        ("the Foo contributors.", [filled("the foo contributors")]),
        # A full stop within the line does not end the name.
        ("J. Random Hacker.\n", [filled("j random hacker")]),
        ("Foo.\nThe code", [filled("foo"), after("the code")]),
        ("Foo\n\nThe code", [filled("foo"), after("the code")]),
        ("Foo */\nint main;", [filled("foo"), after("int main")]),
        # One of the List's words, or its last, in the text behind the licence.
        ("Foo.\n\nSee the end", [filled("foo"), after("see the end")]),
        ("Foo.\n\nSee contributors", [filled("foo"), after("see contributors")]),
        # Most of the List's words: the empty line is within the part.
        (
            "Foo.\n\nHolders or contributors",
            [filled("foo holders or contributors")],
        ),
        # As before: the List's own words, and none.
        (OWN[VIEWS], []),
        (f"{OWN[VIEWS]}.\nThe code", [after("the code")]),
        (
            f"{OWN[VIEWS]} but not for sale",
            [("added", "inside", "but not for sale", None)],
        ),
        ("", [("missing", "variable", None, OWN[VIEWS])]),
        (
            "\n\nOther code",
            [("missing", "variable", None, OWN[VIEWS]), after("other code")],
        ),
    ],
)
def test_a_name_at_the_end_is_one_run(
    detector: LicenseDetector, end: str, runs: list[Brief]
) -> None:
    """Up to the end of its line's sentence, or of its paragraph."""
    assert runs_at_end(detector, VIEWS, end) == runs


def test_html_does_not_say_where_a_line_ends(detector: LicenseDetector) -> None:
    """So the name is not told from the words behind it."""
    runs = runs_at_end(detector, VIEWS, "Foo Bar.<br>\n<p>Other code</p>")
    assert runs == [
        ("missing", "variable", None, OWN[VIEWS]),
        ("added", "after", "foo bar other code", None),
    ]


@pytest.mark.parametrize(("word", "accepted"), [("MATERIALS", True), ("WORK", False)])
def test_the_last_word_of_mit(
    detector: LicenseDetector, word: str, accepted: bool
) -> None:
    """A part that takes two words only: the template says which."""
    assert runs_at_end(detector, "MIT", f"{word}.\n\nThe code") == [
        filled(word.lower(), "MIT"),
        after("the code"),
    ]
    text = long_text("MIT").rstrip().rstrip(".")
    result = detector.compare(text[: -len("SOFTWARE")] + word, "MIT")
    assert result["runs"] is not None
    assert (result["runs"][-1]["accepted"], result["runs"][-1]["open"]) == (
        accepted,
        False,
    )
