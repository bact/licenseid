# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A copy that keeps one optional part of a licence and leaves out another
(``licenseid.fittedtext``): simplejson 4.3.0 has AFL-2.1 with its opening and
without its closing essay, and read as AFL-2.0."""

from types import MappingProxyType
from typing import cast
from unittest import mock

import pytest
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from list_entries import lic_entry
from packaged_list import database_of

from licenseid import fittedtext, similarity
from licenseid.dbreads import list_texts, snapshot
from licenseid.detector import LicenseDetector
from licenseid.fingerprint import FingerprintHits
from licenseid.spdxdata import SpdxData, to_bundle
from licenseid.textcorpus import CodedText, VarRegion, critical_counts
from licenseid.types import CandidateMatch, InternalMatch
from licenseid.wordregion import WordRegions


def _words(stem: str, count: int) -> str:
    return " ".join(f"{stem}{number}" for number in range(count))


OPENING, ESSAY = _words("opening", 40), _words("essay", 60)
TERMS = f"{_words('grant', 90)} {{}} {_words('warranty', 90)}"
#: NC-1.0 has a clause that ND-1.0, which has no essay, lacks.
NC_TERMS, ND_TERMS = TERMS.format(_words("trade", 9)), TERMS.format("")
#: Opening, terms and essay of each licence with optional parts: BIG-1.0 is
#: most of all its essay, TINY-1.0 has under 40 words without it.
PARTS = {
    "NC-1.0": (OPENING, NC_TERMS, ESSAY),
    "BIG-1.0": (_words("begin", 10), _words("big", 60), _words("annex", 180)),
    "TINY-1.0": (_words("start", 10), _words("tiny", 25), _words("note", 30)),
}


def _template(opening: str, terms: str, essay: str) -> str:
    return (
        f"<<beginOptional>>{opening}<<endOptional>> {terms}"
        f" <<beginOptional>>{essay}<<endOptional>>"
    )


@pytest.fixture(name="detector", scope="module")
def _detector(tmp_path_factory: pytest.TempPathFactory) -> LicenseDetector:
    texts = {name: " ".join(parts) for name, parts in PARTS.items()}
    texts["ND-1.0"] = f"{OPENING} {ND_TERMS}"
    templates = {name: _template(*parts) for name, parts in PARTS.items()}
    raw = to_bundle(
        SpdxData(
            "9.99",
            None,
            tuple(lic_entry(name, f"Name {name}") for name in texts),
            (),
            MappingProxyType(texts),
            MappingProxyType({**templates, "ND-1.0": texts["ND-1.0"]}),
        )
    )
    path = tmp_path_factory.mktemp("fitted") / "licenses.db"
    return LicenseDetector(str(database_of(raw, path).db_path))


@pytest.mark.parametrize(
    "text",
    [
        f"{OPENING} {NC_TERMS}",
        f"{NC_TERMS} {ESSAY}",
        f"{OPENING} {NC_TERMS} {ESSAY}",
        NC_TERMS,
    ],
    ids=["no essay", "no opening", "whole", "core"],
)
def test_each_optional_part_may_be_left_out(
    detector: LicenseDetector, text: str
) -> None:
    """One, the other, both or none: the licence is the same."""
    found = detector.detect(text=text)[0]
    assert (found["expression"], found["similarity"]) == ("NC-1.0", 1.0)
    assert found["exact"] is (text == f"{OPENING} {NC_TERMS} {ESSAY}")
    assert detector.texts(text) == ["NC-1.0"]


def test_a_missing_term_is_no_part_left_out(detector: LicenseDetector) -> None:
    """The licence without the clause is the other one."""
    text = f"{OPENING} {ND_TERMS}"
    assert detector.detect(text=text)[0]["expression"] == "ND-1.0"
    assert detector.texts(text) == ["ND-1.0"]


def test_a_text_most_of_which_is_optional_is_found(detector: LicenseDetector) -> None:
    """28 % of BIG-1.0's words are enough; 35 words of TINY-1.0 are not."""
    big, tiny = (" ".join(PARTS[name][:2]) for name in ("BIG-1.0", "TINY-1.0"))
    assert detector.texts(big) == ["BIG-1.0"]
    assert detector.texts(f"{tiny} {_words('other', 20)}") is None


@pytest.mark.parametrize(("words", "asked"), [(79, 0), (80, 1), (250, 1), (251, 0)])
def test_only_an_input_of_about_the_length_asks(words: int, asked: int) -> None:
    """Shorter than the core (100 words) or longer than the text (200)."""
    regions = mock.Mock(spec=["region", "fitted"])
    regions.region.return_value = regions.fitted.return_value = None
    candidate = CandidateMatch(
        license_id="X-1.0",
        search_text=_words("x", 200),
        core_text=_words("x", 100),
        core_word_count=100,
    )
    query = similarity.query_of(_words("y", words), regions)
    similarity.calculate_base_similarity(query, candidate)
    assert regions.fitted.call_count == asked


def test_the_text_of_another_build_is_left_alone(detector: LicenseDetector) -> None:
    """The parts are ranges of the text the corpus holds, of no other."""
    with snapshot(detector.db):
        corpus = list_texts(detector.db).source().corpus(["NC-1.0"])
    regions = WordRegions(f"{OPENING} {NC_TERMS}", lambda: corpus)
    assert regions.fitted("NC-1.0", "another text") is None
    fitted = regions.fitted("NC-1.0", " ".join(PARTS["NC-1.0"]))
    assert fitted == (f"{OPENING} {NC_TERMS}", 229)
    assert regions.fitted("no-such-id", "another text") is None


# -- Unit rows ------------------------------------------------------------

#: Ten tokens of an optional part, ten terms, ten of another part, two terms.
CODES = "abcdefghij" + "0123456789" + "klmnopqrst" + "xy"


def _coded(
    *optional: tuple[int, int], regions: tuple[VarRegion, ...] = ()
) -> CodedText:
    text = " ".join(CODES)
    return CodedText(
        "X-1.0", False, text, CODES, critical_counts(CODES), regions, optional
    )


@pytest.mark.parametrize(
    ("optional", "held", "absent"),
    [
        (((0, 10), (20, 30)), "abcdefghij0123456789", [(20, 30)]),
        (((0, 10), (20, 30)), "0123456789klmnopqrst", [(0, 10)]),
        (((0, 10), (20, 30)), CODES, []),
        # Every part is absent: the text is the core.
        (((0, 10), (20, 30)), "0123456789", []),
        # Three of the six n-grams are half of them: held.
        (((0, 10), (20, 30)), "abcdefghijklmnopq", []),
        (((0, 10), (20, 30)), "abcdefghijklmnop", [(20, 30)]),
        # A part of eight words is left out, one of seven stays.
        (((0, 10), (20, 28)), "abcdefghij", [(20, 28)]),
        (((0, 10), (20, 27)), "abcdefghij", []),
        ((), "abcdefghij", []),
    ],
)
def test_the_parts_an_input_lacks(
    optional: tuple[tuple[int, int], ...], held: str, absent: list[tuple[int, int]]
) -> None:
    """Half the n-grams of a part are enough to hold it."""
    found = fittedtext.parts_left_out(_coded(*optional), fittedtext.grams_of(held))
    assert found == absent


def test_unknown_parts_are_never_left_out() -> None:
    """A database that does not know the parts says nothing of them."""
    coded = CodedText("X-1.0", False, " ".join(CODES), CODES, (), (), None)
    assert not fittedtext.parts_left_out(coded, set())


def test_a_text_without_parts_keeps_its_variable_parts_in_place() -> None:
    """One that a cut touches is dropped."""
    regions = (
        VarRegion(2, 4, "in a part"),
        VarRegion(12, 15, "a term"),
        VarRegion(18, 22, "across"),
        VarRegion(30, 31, "last"),
    )
    coded = _coded((0, 10), (20, 30), regions=regions)
    cut = fittedtext.without_parts(coded, [(0, 10), (20, 30)])
    assert cut is not None
    assert (cut.text, cut.codes) == ("0 1 2 3 4 5 6 7 8 9 x y", "0123456789xy")
    assert cut.regions == (VarRegion(2, 5, "a term"), VarRegion(10, 11, "last"))
    middle = fittedtext.without_parts(coded, [(20, 30)])
    assert middle is not None and middle.codes == "abcdefghij0123456789xy"
    assert middle.regions[-1] == VarRegion(20, 21, "last")
    assert fittedtext.without_parts(coded, [(0, 32)]) is None


def _match(window: str, coverage: float) -> InternalMatch:
    fields = {"license_id": "X-1.0", "best_window": window, "score": 0.9}
    return cast(InternalMatch, {**fields, "coverage": coverage})


@pytest.mark.parametrize(
    ("window", "coverage", "own", "score"),
    [
        ("the terms of x", 1.0, {}, 0.94),
        ("the terms of x", 1.0, {"X-1.0": 0.4}, 0.94),
        ("the terms of x", 1.0, {"X-1.0": 1.0}, 0.95),
        # Whole words only; a fragment; the whole text.
        ("the terms of xy", 1.0, {}, 0.9),
        ("the terms of x", 0.79, {}, 0.9),
        ("the terms of x essay", 1.0, {}, 0.9),
    ],
)
def test_a_rivals_fingerprint_that_a_shorter_text_holds(
    window: str, coverage: float, own: dict[str, float], score: float
) -> None:
    """AFL-2.0 got a bonus for words AFL-2.1 has too: all the fingerprints of
    AFL-2.1 are in the essay that the input leaves out."""
    match = _match(window, coverage)
    similarity.boost_by_fingerprint(
        [match],
        FingerprintHits({"Y-1.0": 0.8, **own}, {"terms of x": 0.8}),
        [CandidateMatch(license_id="X-1.0", search_text="the terms of x essay")],
    )
    assert match["score"] == pytest.approx(score)
