# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The rules of ``licenseid.textruns`` and ``licenseid.textcompare`` on small
word lists: which of equal alignments is taken, and where a run stands."""

import pytest

from licenseid import textcompare
from licenseid.textcorpus import TextCorpus, TextRow
from licenseid.textruns import Block, Pair, Run, find_runs, settled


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
    """They are missing by themselves; in a text whose optional parts are not
    known nothing is told apart."""
    runs = find_runs(pair("a o b", "x", optional), [])
    assert runs == [
        Run("replaced", "inside" if optional else "unknown", (0, 3), (0, 1))
    ]
    runs = find_runs(pair("o a b o", "x b", "o--o"), [(2, 1, 1)])
    assert runs == [
        Run("missing", "optional", (0, 1), (0, 0)),
        Run("replaced", "inside", (1, 2), (0, 1)),
        Run("missing", "optional", (3, 4), (2, 2)),
    ]


def _optional(text: str, core: str | None) -> str | None:
    corpus = TextCorpus.build([TextRow("X", text, core, ("X",))])
    entry = corpus.entry("X")
    assert entry is not None
    words = textcompare.optional_words(entry)
    return None if words is None else "".join("o" if word else "-" for word in words)


@pytest.mark.parametrize(
    ("text", "core", "expected"),
    [
        ("title a b c d", "a b c d", "o----"),
        ("a b c d end", "a b c d", "----o"),
        # "a" of the title is not the "a" the core starts with.
        ("a new title a b c d", "a b c d", "ooo----"),
        # One cut, not "x" and "y a b".
        ("a x b y a b c d", "a b c d", "oooo----"),
        ("a b c d", None, None),
        ("a b c d", "a x", None),
    ],
)
def test_optional_words(text: str, core: str | None, expected: str | None) -> None:
    """The words a core lacks, as the fewest cuts."""
    assert _optional(text, core) == expected


def _located(words: list[str], file: list[str]) -> list[Block]:
    corpus = TextCorpus.build([TextRow("X", " ".join(words), None, ("X",))])
    entry = corpus.entry("X")
    assert entry is not None
    # pylint: disable-next=protected-access
    return textcompare._located(entry, corpus.encode(file))


def test_half_of_a_licence_is_compared() -> None:
    """50 of 100 words are located; 49 are another text."""
    words = [f"w{number}" for number in range(100)]
    assert _located(words, words[:50]) == [(0, 0, 50)]
    assert _located(words, words[:49]) == []


def test_a_chance_match_far_from_the_licence_is_none() -> None:
    """Three words or fewer, more than ten words from the rest."""
    words = [f"w{number}" for number in range(100)]
    far = [f"x{number}" for number in range(11)]
    rest = (3, 14, 97)
    assert _located(words, words[:3] + far + words[3:]) == [rest]
    assert _located(words, words[:3] + far[:10] + words[3:]) == [(0, 0, 3), (3, 13, 97)]
    assert _located(words, words[:97] + far + words[97:]) == [(0, 0, 97)]
