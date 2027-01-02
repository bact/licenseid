# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A copy that keeps one optional part of a licence and leaves out another
(``licenseid.fittedtext``): simplejson 4.3.0 has AFL-2.1 with its opening and
without its closing essay, and read as AFL-2.0."""

from dataclasses import replace
from types import MappingProxyType
from typing import Any, cast
from unittest import mock

import pytest
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from list_entries import lic_entry
from packaged_list import database_of

from licenseid import fittedtext, similarity, textdoubt, wholetexts
from licenseid.dbreads import list_texts, own_fingerprints, snapshot
from licenseid.detector import LicenseDetector
from licenseid.fingerprint import FingerprintHits
from licenseid.spdxdata import SpdxData, to_bundle
from licenseid.textcorpus import CodedText, VarRegion, critical_counts
from licenseid.textlocate import Fit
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
    "BIG-1.0": (_words("begin", 20), _words("big", 60), _words("annex", 200)),
    "TINY-1.0": (_words("start", 20), _words("tiny", 15), _words("note", 30)),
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
    """29 % of BIG-1.0's words are enough; 35 words of TINY-1.0 are not."""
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


def test_a_cut_text_that_is_doubted_leaves_its_place(
    detector: LicenseDetector, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The core of ZPL-2.0 is named where the text cut to the input is not."""
    text = " ".join(PARTS["BIG-1.0"][:2])
    asked: list[bool] = []

    def doubted(_search: object, hit: Any) -> bool:
        asked.append(hit.coded.is_fitted)
        return bool(hit.coded.is_fitted)

    monkeypatch.setattr(wholetexts, "doubted", doubted)
    assert detector.texts(text) == ["BIG-1.0"]
    assert asked == [True, False]


@pytest.mark.parametrize(
    ("hit_cut", "other_cut", "doubt"),
    [(False, False, True), (False, True, False), (True, True, True)],
)
def test_a_cut_text_doubts_only_another(
    hit_cut: bool, other_cut: bool, doubt: bool
) -> None:
    """ECL-2.0 cut to the input doubted a shortened copy of Apache-2.0."""
    hit, other = (
        mock.Mock(row_id=name, start=0, end=50, fit=Fit(key, 9, 500))
        for name, key in (("A", 400), ("B", 410))
    )
    for item, cut in ((hit, hit_cut), (other, other_cut)):
        item.coded = replace(_coded(), text="x" * 600, is_fitted=cut)
    search = mock.Mock(items=[other], starts=[0], widest=50)
    search.span.return_value, search.fit.return_value = (0, 50), other.fit
    assert textdoubt.doubted(search, hit) is doubt


def test_the_fingerprints_of_a_licence_are_its_own(detector: LicenseDetector) -> None:
    """Of a licence in the database; none of one that is not."""
    read = own_fingerprints(detector.db)
    kept = read("TINY-1.0")
    assert kept and all(ngram in " ".join(PARTS["TINY-1.0"]) for ngram in kept)
    assert not read("NONE-1.0")


# -- Unit rows ------------------------------------------------------------

#: 20 tokens of an optional part, ten terms, 20 of another part, two terms.
FIRST, MIDDLE = "abcdefghijklmnopqrst", "0123456789"
SECOND, LAST = "ABCDEFGHIJKLMNOPQRST", "xy"
CODES = FIRST + MIDDLE + SECOND + LAST
ENDS = ((0, 20), (30, 50))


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
        (ENDS, FIRST + MIDDLE, [(30, 50)]),
        (ENDS, MIDDLE + SECOND, [(0, 20)]),
        (ENDS, CODES, []),
        # Every part is absent: the text is the core.
        (ENDS, MIDDLE, []),
        # Eight of the 16 n-grams are half of them: held.
        (ENDS, FIRST + SECOND[:12], []),
        (ENDS, FIRST + SECOND[:11], [(30, 50)]),
        # A part of 20 words is left out, one of 19 (a title) stays.
        (((0, 20), (30, 49)), FIRST, []),
        ((), FIRST, []),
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
        VarRegion(22, 25, "a term"),
        VarRegion(28, 32, "across"),
        VarRegion(50, 51, "last"),
    )
    coded = _coded(*ENDS, regions=regions)
    cut = fittedtext.without_parts(coded, list(ENDS))
    assert cut is not None
    assert (cut.text, cut.codes) == ("0 1 2 3 4 5 6 7 8 9 x y", MIDDLE + LAST)
    assert cut.regions == (VarRegion(2, 5, "a term"), VarRegion(10, 11, "last"))
    middle = fittedtext.without_parts(coded, [(30, 50)])
    assert middle is not None and middle.codes == FIRST + MIDDLE + LAST
    assert middle.regions[-1] == VarRegion(30, 31, "last")
    assert fittedtext.without_parts(coded, [(0, 52)]) is None


def _match(window: str, coverage: float = 1.0, name: str = "X-1.0") -> InternalMatch:
    fields = {"license_id": name, "best_window": window, "score": 0.9}
    return cast(InternalMatch, {**fields, "coverage": coverage, "similarity": 0.9})


WHOLE = "the terms of x essay"


def _boosted(
    matches: list[InternalMatch], hits: dict[str, float], own: list[str]
) -> list[float]:
    """The scores after the bonus; "terms of x" is a fingerprint of Y-1.0."""
    similarity.boost_by_fingerprint(
        matches,
        FingerprintHits({"Y-1.0": 0.8, **hits}, {"of x": 0.4, "terms of x": 0.8}),
        [
            CandidateMatch(license_id=match["license_id"], search_text=WHOLE)
            for match in matches
        ],
        lambda _license_id: own,
    )
    return [round(match["score"], 4) for match in matches]


@pytest.mark.parametrize(
    ("window", "coverage", "hits", "own", "score"),
    [
        ("the terms of x", 1.0, {}, ["x essay"], 0.94),
        # It has a bonus of its own; its own words are in the text compared.
        ("the terms of x", 1.0, {"X-1.0": 0.2}, ["x essay"], 0.91),
        ("the terms of x", 1.0, {}, ["x essay", "the terms"], 0.9),
        # Whole words only; a fragment; the whole text.
        ("the terms of xy", 1.0, {}, ["x essay"], 0.9),
        # It lacks one of the two: a cut OSL-2.1 has clauses AFL-2.1 has not.
        ("terms and of x", 1.0, {}, ["x essay"], 0.9),
        ("the terms of x", 0.79, {}, ["x essay"], 0.9),
        ("the terms of x", 0.8, {}, ["x essay"], 0.94),
        (WHOLE, 1.0, {}, [], 0.9),
    ],
)
def test_a_rivals_fingerprint_that_a_shorter_text_holds(
    window: str, coverage: float, hits: dict[str, float], own: list[str], score: float
) -> None:
    """AFL-2.0 got a bonus for words AFL-2.1 has too: all the fingerprints of
    AFL-2.1 are in the essay that the input leaves out. TGPPL-1.0 has the
    words of OSL-3.0, but words of its own as well that a cut OSL-3.0 lacks."""
    assert _boosted([_match(window, coverage)], hits, own) == [score]


def test_only_the_closest_borrows_a_bonus_and_twins_alike() -> None:
    """HPND-sell-variant-critical-systems passed a closer HPND-sell-variant."""
    near, twin, far = (_match("the terms of x", name=name) for name in "ABC")
    far["similarity"] = 0.89
    assert _boosted([far, near, twin], {}, []) == [0.9, 0.94, 0.94]
