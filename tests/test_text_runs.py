# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The rules of ``licenseid.textruns`` and ``licenseid.textcompare`` on small
word lists: which of equal alignments is taken, and where a run stands."""

from dataclasses import replace

import pytest

from licenseid import textcompare
from licenseid.textcorpus import TextCorpus, TextRow, VarRegion
from licenseid.textruns import Block, Pair, Run, find_runs, settled, without_fragments


def pair(licence: str, file: str, optional: str | None = None) -> Pair:
    """Two word lists; *optional* has an ``o`` for each optional word."""
    marks = None if optional is None else [mark == "o" for mark in optional]
    return Pair(licence.split(), file.split(), marks, ())


def test_settled_takes_up_a_block() -> None:
    """The first "the" is matched by chance: the words before "z" are one
    block, not two."""
    words = pair("x y the z", "x the no y the z")
    blocks = [(0, 0, 1), (2, 1, 1), (3, 5, 1)]
    assert settled(words, blocks, lambda word: False) == [(0, 0, 1), (2, 4, 2)]


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [(1, [(0, 0, 1), (1, 3, 2)]), (None, [(0, 0, 2), (2, 4, 1)])],
)
def test_settled_starts_where_a_sentence_does(
    sentence: int | None, expected: list[Block]
) -> None:
    """ "the no" and "no the" are both added to ``x the y``."""
    words = pair("x the y", "x the no the y")
    blocks = [(0, 0, 2), (2, 4, 1)]
    assert settled(words, blocks, lambda word: word == sentence) == expected


def test_settled_moves_missing_words_left() -> None:
    """As ``optional_words`` moves the words a core lacks."""
    words = pair("a b a c", "a c")
    blocks = settled(words, [(0, 0, 1), (3, 1, 1)], lambda word: False)
    assert blocks == [(2, 0, 2)]


@pytest.mark.parametrize(
    ("file", "blocks", "expected"),
    [
        ("t new a b", [(0, 0, 1), (1, 2, 2)], Run("added", "before", (1, 1), (1, 2))),
        ("t a new b", [(0, 0, 2), (2, 3, 1)], Run("added", "inside", (2, 2), (2, 3))),
        ("t a b new", [(0, 0, 3)], Run("added", "after", (3, 3), (3, 4))),
    ],
)
def test_words_added_beside_the_terms(
    file: str, blocks: list[Block], expected: Run
) -> None:
    """``t`` is an optional title: right after it is still before the terms."""
    assert find_runs(pair("t a b", file, "o--"), blocks) == [expected]


@pytest.mark.parametrize("optional", ["-o-", None])
def test_optional_words_at_the_ends_of_a_replaced_part(optional: str | None) -> None:
    """They are left out by themselves; in a text whose optional parts are not
    known nothing is told apart."""
    runs = find_runs(pair("a o b", "x", optional), [])
    assert runs == [
        Run("replaced", "inside" if optional else "unknown", (0, 3), (0, 1))
    ]
    runs = find_runs(pair("o a b o", "x b", "o--o"), [(2, 1, 1)])
    assert runs == [
        Run("omitted", "optional", (0, 1), (0, 0)),
        Run("replaced", "inside", (1, 2), (0, 1)),
        Run("omitted", "optional", (3, 4), (2, 2)),
    ]
    runs = find_runs(pair("a b o", "a x", "--o"), [(0, 0, 1)])
    assert runs == [
        Run("replaced", "inside", (1, 2), (1, 2)),
        Run("omitted", "optional", (2, 3), (2, 2)),
    ]


def _located(
    words: list[str], file: list[str], optional: tuple[tuple[int, int], ...] = ()
) -> list[Block]:
    row = TextRow("X", " ".join(words), None, ("X",), optional=optional)
    corpus = TextCorpus.build([row])
    entry = corpus.entry("X")
    assert entry is not None
    # pylint: disable-next=protected-access
    return textcompare._located(entry, corpus.encode(file))


def test_half_of_a_licence_is_compared() -> None:
    """50 of 100 words are located; 49 are another text."""
    words = [f"w{number}" for number in range(100)]
    assert _located(words, words[:50]) == [(0, 0, 50)]
    assert _located(words, words[:49]) == []


def test_half_of_the_terms_is_enough() -> None:
    """The optional parts are left out of the share: 40 of 80 words."""
    words = [f"w{number}" for number in range(100)]
    assert _located(words, words[:40], ((80, 100),)) == [(0, 0, 40)]
    assert _located(words, words[:39], ((80, 100),)) == []


def test_words_in_the_place_of_the_start_of_an_optional_part() -> None:
    """They may be a new term: the word before them is one."""
    runs = find_runs(pair("a b c d", "a x c d", ".oo."), [(0, 0, 1), (2, 2, 2)])
    assert [(run.kind, run.place) for run in runs] == [
        ("omitted", "optional"),
        ("added", "inside"),
    ]


@pytest.mark.parametrize(
    ("pattern", "is_open"),
    [(".+", True), ("[^.]+", True), ("[^.]+\\.", True), ("the|a", False)]
    + [("\\.+", False), ("[ab]+", False)],
)
def test_a_pattern_that_takes_any_words_is_open(pattern: str, is_open: bool) -> None:
    """Normalisation leaves no full stop to end "[^.]+"."""
    regions = (VarRegion(1, 2, pattern),)
    both = Pair(["x", "the", "y"], ["x", "acme", "co", "y"], [False] * 3, regions)
    (run,) = find_runs(both, [(0, 0, 1), (2, 3, 1)])
    assert run.open is is_open


def test_a_chance_match_far_from_the_licence_is_none() -> None:
    """Three words or fewer, more than ten words from the rest."""
    words = [f"w{number}" for number in range(100)]
    far = [f"x{number}" for number in range(11)]
    rest = (3, 14, 97)
    assert _located(words, words[:3] + far + words[3:]) == [rest]
    assert _located(words, words[:3] + far[:10] + words[3:]) == [(0, 0, 3), (3, 13, 97)]
    assert _located(words, words[:97] + far + words[97:]) == [(0, 0, 97)]


@pytest.mark.parametrize(
    ("licence", "file", "optional", "blocks"),
    [
        ("a b a c", "a c", ".oo.", [(0, 0, 1), (3, 1, 1)]),
        ("x a b a c", "x a c", "..oo.", [(0, 0, 2), (4, 2, 1)]),
        ("x a b a c", "x a c", ".oo..", [(0, 0, 2), (4, 2, 1)]),
    ],
)
def test_missing_words_are_optional_where_they_can_be(
    licence: str, file: str, optional: str, blocks: list[Block]
) -> None:
    """Of the equal readings ("a b" or "b a" left out), the template's."""
    both = pair(licence, file, optional)
    runs = find_runs(both, settled(both, blocks, lambda _: False))
    assert [run.place for run in runs] == ["optional"]


@pytest.mark.parametrize(
    ("title", "part", "at", "size", "kept"),
    [
        (0, 30, 15, 9, False),
        (0, 30, 15, 10, True),  # ten words are a match
        (0, 14, 9, 5, True),  # nine words missing before them
        (0, 15, 10, 5, False),  # ten
        (0, 15, 0, 5, True),  # they go on from the terms
        (40, 0, 7, 5, True),  # the title
        (40, 0, 8, 5, False),  # a preamble after it
    ],
)
def test_a_few_words_of_a_part_left_out(
    title: int, part: int, at: int, size: int, kept: bool
) -> None:
    """The licence: an optional title, 20 terms, another optional *part*. The
    file: the terms, and *size* words of one of the two, from its word *at*."""
    words = [f"w{number}" for number in range(title + 20 + part)]
    marks = "o" * title + "." * 20 + "o" * part
    terms = (title, size if title else 0, 20)
    few = (at, 0, size) if title else (20 + at, 20, size)
    blocks = sorted([terms, few])
    both = pair(" ".join(words), " ".join(words), marks)
    assert without_fragments(both, blocks) == (blocks if kept else [terms])


@pytest.mark.parametrize(
    ("marks", "accepted"), [("3 2 1", True), ("4 3 2 1", None), ("2 b", True)]
)
def test_list_marks_that_stand_together(marks: str, accepted: bool | None) -> None:
    """Three at most, one of them a letter."""
    regions = (VarRegion(1, 1, ".{0,20}"),)
    size = len(marks.split())
    both = Pair(["x", "y"], ["x", *marks.split(), "y"], [False] * 2, regions)
    (run,) = find_runs(both, [(0, 0, 1), (1, size + 1, 1)])
    assert run.accepted is accepted


@pytest.mark.parametrize(
    ("start", "size", "kind"),
    [
        (7, 1, "omitted"),  # in the title
        (8, 1, "missing"),  # after it
        (45, 30, "missing"),  # words of the part on both sides
        (40, 9, "missing"),  # a few at its start
        (40, 10, "omitted"),
        (91, 9, "missing"),  # a few at its end
        (90, 10, "omitted"),
        (40, 60, "omitted"),  # the whole part
    ],
)
def test_words_left_out_of_an_optional_part(start: int, size: int, kind: str) -> None:
    """The licence: a preamble of 20 words, 20 terms, an optional part of 60."""
    words = [f"w{number}" for number in range(100)]
    end = start + size
    both = pair(
        " ".join(words),
        " ".join(words[:start] + words[end:]),
        "o" * 20 + "." * 20 + "o" * 60,
    )
    blocks = [(0, 0, start), (end, start, 100 - end)][: 2 if end < 100 else 1]
    (run,) = find_runs(both, blocks)
    assert (run.kind, run.place, run.license) == (kind, "optional", (start, end))


@pytest.mark.parametrize(
    ("optional", "in_a_sentence", "place"),
    [
        ("oo.", False, "before"),  # a line of its own in the title
        ("oo.", True, "optional"),
        (".oo", False, "after"),
        (".oo", True, "optional"),
        (".oo.", False, "optional"),
    ],
)
def test_words_added_to_an_optional_part(
    optional: str, in_a_sentence: bool, place: str
) -> None:
    """*in_a_sentence*: they go on from the word before them."""
    words = [f"w{number}" for number in range(len(optional))]
    at = optional.index("o") + 1
    file = " ".join([*words[:at], "x", *words[at:]])
    both = replace(
        pair(" ".join(words), file, optional), joined=lambda word: in_a_sentence
    )
    (run,) = find_runs(both, [(0, 0, at), (at, at + 1, len(words) - at)])
    assert (run.kind, run.place) == ("added", place)
