# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The runs of words in which a file differs from a List text, from the
matching blocks of the two (``licenseid.textcompare``).

A run is a fact, never a verdict: what matters is the caller's to judge.
Every word outside the blocks is in a run, so nothing is left out silently.
Words are compared whole.

The steps:

1. ``settled``: an edit has several equal alignments ("the" of an added
   sentence for the "the" after it). One is taken: blocks slide together
   where they can, then to where a sentence of the file starts.
2. ``_fills``: a replaceable part of the template takes all the file's words
   between its matched neighbours, as one run. Where a holder's name ends and
   a sentence beside it starts cannot be told.
3. ``find_runs``: what is left between blocks and fills is missing, added
   or replaced.
"""

import re
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass
from typing import Final, NamedTuple

from licenseid.comparetypes import Kind, Place
from licenseid.templatevars import fill_matches
from licenseid.textcorpus import VarRegion
from licenseid.textmask import chain_pattern, var_chains

#: A matching block: where it starts in the licence and in the file, and its
#: size, in words.
Block = tuple[int, int, int]
Span = tuple[int, int]

# A pattern with a wildcard takes any words there: ".+", ".*", ".{0,5000}".
_WILDCARD: Final = re.compile(r"(?<!\\)\.[*+{]")
# The part the List has for a list mark, "1." or "*": any 20 characters, which
# would take "not" or "Do no evil with it.".
_MARK_PATTERN: Final = ".{0,20}"
_MARK: Final = re.compile(r"[0-9]{1,3}|[a-z]|[ivx]{1,5}")


class Run(NamedTuple):
    """One difference, in words: *license* words of the List text and the
    *file* words in their place, either of them empty."""

    kind: Kind
    place: Place
    license: Span
    file: Span
    accepted: bool | None = None
    open: bool | None = None


@dataclass(frozen=True)
class Pair:
    """The words of the *licence* and of the *file*, which licence words are
    *optional* (None: not known), the template's replaceable *regions*, and
    the file words with the *ends* of a sentence or paragraph before them."""

    licence: Sequence[str]
    file: Sequence[str]
    optional: Sequence[bool] | None
    regions: Sequence[VarRegion]
    ends: Collection[int] = ()


def slide_missing(words: Sequence[str], spans: Sequence[Span]) -> list[Span]:
    """*spans* (left out of *words*, in order), each moved as far left as the
    words left over stay the same, those that meet made one: the one form of
    "a b" and "b a" cut out of "a b a"."""
    moved: list[Span] = []
    for start, end in spans:
        floor = moved[-1][1] if moved else 0
        while start > floor and words[start - 1] == words[end - 1]:
            start, end = start - 1, end - 1
        if moved and start == moved[-1][1]:
            start = moved.pop()[0]
            floor = moved[-1][1] if moved else 0
            while start > floor and words[start - 1] == words[end - 1]:
                start, end = start - 1, end - 1
        moved.append((start, end))
    return moved


def settled(
    pair: Pair, blocks: Sequence[Block], starts_sentence: Callable[[int], bool]
) -> list[Block]:
    """*blocks*, of the equal alignments the one that reads best (step 1).
    *starts_sentence* says whether a file word starts a line or sentence."""
    out: list[Block] = []
    for block in blocks:
        while out:
            joined = _slid(pair, out[-1], block)
            if joined is None:
                break
            out.pop()  # the block before is taken up whole
            block = joined
        out.append(block)
    for at in range(1, len(out)):
        out[at - 1 : at + 1] = _at_sentence(pair, out[at - 1], out[at], starts_sentence)
    return out


def _room(pair: Pair, before: Block, after: Block) -> int:
    """How many words can pass from the end of *before* to the start of
    *after*, one side of the gap between them being empty."""
    text_end, file_end = before[0] + before[2], before[1] + before[2]
    if text_end == after[0]:
        words, end, last = pair.file, file_end, after[1]
    elif file_end == after[1]:
        words, end, last = pair.licence, text_end, after[0]
    else:
        return 0
    count = 0
    while count < before[2] and words[end - 1 - count] == words[last - 1 - count]:
        count += 1
    return count


def _slid(pair: Pair, before: Block, after: Block) -> Block | None:
    """*after* with all of *before* taken up, if it can be."""
    size = before[2]
    if _room(pair, before, after) < size:
        return None
    return after[0] - size, after[1] - size, after[2] + size


def _at_sentence(
    pair: Pair, before: Block, after: Block, starts_sentence: Callable[[int], bool]
) -> tuple[Block, Block]:
    """The two blocks with an added run between them moved to start where a
    sentence does, and a missing one as far left as it goes."""
    room = _room(pair, before, after)
    shift = room
    if before[0] + before[2] == after[0]:  # added words
        file_end = before[1] + before[2]
        shifts = [s for s in range(room + 1) if starts_sentence(file_end - s)]
        shift = shifts[0] if shifts else 0
    return (
        (before[0], before[1], before[2] - shift),
        (after[0] - shift, after[1] - shift, after[2] + shift),
    )


class _Matches:
    """Which file word each licence word is matched with."""

    def __init__(self, count: int, blocks: Sequence[Block]) -> None:
        self.of: list[int | None] = [None] * count
        for text, file, size in blocks:
            self.of[text : text + size] = range(file, file + size)

    def whole(self, start: int, end: int) -> bool:
        """Whether every licence word from *start* to *end* is matched."""
        return None not in self.of[start:end]

    def fill(self, start: int, end: int) -> Span | None:
        """The file words in the place of licence words *start* to *end*:
        from the matched word before to the matched word after. A neighbour
        that is not matched (a title the file lacks) is replaced by the
        first or last match within the part; None without either."""
        inner = [at for at in self.of[start:end] if at is not None]
        before = self.of[start - 1] if start else None
        after = self.of[end] if end < len(self.of) else None
        if (before is None or after is None) and not inner:
            return None
        low = inner[0] if before is None else before + 1
        high = inner[-1] + 1 if after is None else after
        return low, high


def _taken(
    chain: Sequence[VarRegion], own: Sequence[str], words: Sequence[str]
) -> tuple[bool, bool]:
    """Whether the parts of *chain*, *own* in the List, take *words*, and
    whether they take any words at all. A list mark takes another mark."""
    is_mark = all(region.pattern == _MARK_PATTERN for region in chain) and _marks(own)
    if is_mark:
        return _marks(words), False
    pattern = chain_pattern([region.pattern for region in chain])
    is_open = any(_WILDCARD.search(region.pattern) for region in chain)
    return fill_matches(pattern, " ".join(words)), is_open


def _marks(words: Sequence[str]) -> bool:
    """Whether *words* are what is left of list marks, or none."""
    return all(_MARK.fullmatch(word) for word in words)


def _stands_apart(pair: Pair, matched: Sequence[int | None], fill: Span) -> bool:
    """Whether the words of *fill* beside and between the *matched* ones, the
    List's own words of the part, are sentences of their own."""
    own = [at for at in matched if at is not None]
    if not own:
        return False
    low, high = fill
    added = [(a + 1, b) for a, b in zip([low - 1, *own], [*own, high]) if a + 1 < b]
    return all(
        (start == low or start in pair.ends) and (end == high or end in pair.ends)
        for start, end in added
    )


def _fills(pair: Pair, matches: _Matches) -> tuple[list[Run], list[tuple[Span, Span]]]:
    """The replaceable parts (step 2): a run for each whose words are not
    the List's own, and the licence and file words that each settles."""
    runs: list[Run] = []
    done: list[tuple[Span, Span]] = []
    for chain in var_chains(pair.regions):
        start, end = chain[0].start, max(region.end for region in chain)
        fill = matches.fill(start, end)
        if fill is None or (start == end and fill[0] == fill[1]):
            continue
        words = pair.file[slice(*fill)]
        if words != pair.licence[start:end]:
            accepted, is_open = _taken(chain, pair.licence[start:end], words)
            # The List's words and more: the more is added, where the part
            # does not take it or a sentence ends between the two.
            if matches.whole(start, end) and (
                not accepted or _stands_apart(pair, matches.of[start:end], fill)
            ):
                continue
            runs.append(
                Run("filled", "variable", (start, end), fill, accepted, is_open)
            )
        done.append(((start, end), fill))
    return runs, done


class _Places:
    """Where the words of a licence stand."""

    def __init__(self, pair: Pair) -> None:
        count = len(pair.licence)
        inside: Place = "unknown" if pair.optional is None else "inside"
        self.of: list[Place] = [
            "optional" if pair.optional is not None and pair.optional[at] else inside
            for at in range(count)
        ]
        for region in pair.regions:
            self.of[region.start : region.end] = ["variable"] * (
                region.end - region.start
            )
        fixed = [at for at, place in enumerate(self.of) if place == inside]
        self.first = fixed[0] if fixed else 0
        self.last = fixed[-1] if fixed else count - 1
        self.inside = inside

    def added(self, at: int) -> Place:
        """The place of words added before licence word *at*."""
        if at <= self.first:
            return "before"
        if at > self.last:
            return "after"
        both = self.of[at - 1] == self.of[at] == "optional"
        return "optional" if both else self.inside


def find_runs(pair: Pair, blocks: Sequence[Block]) -> list[Run]:
    """Every difference of *pair*, whose words match in *blocks*, in the
    order of both texts: the licence with each run put in place of its words
    is the file."""
    matches = _Matches(len(pair.licence), blocks)
    runs, done = _fills(pair, matches)
    # The words settled: those of the fills, and the matched ones outside.
    taken: list[tuple[Span, Span]] = list(done)
    filled = [False] * len(pair.licence)
    for (start, end), _ in done:
        filled[start:end] = [True] * (end - start)
    for at, file in enumerate(matches.of):
        if file is not None and not filled[at]:
            taken.append(((at, at + 1), (file, file + 1)))
    taken.sort()
    places = _Places(pair)
    text_at = file_at = 0
    for (start, end), (low, high) in [
        *taken,
        ((len(pair.licence),) * 2, (len(pair.file),) * 2),
    ]:
        if start > text_at or low > file_at:
            runs += _gap(places, (text_at, start), (file_at, low))
        text_at, file_at = end, high
    return sorted(runs, key=lambda run: (run.license, run.file))


def _gap(places: _Places, licence: Span, file: Span) -> list[Run]:
    """The runs of one gap: each stretch of missing words of one place, or,
    with file words there too, the words of the terms replaced by them."""
    low, high = file
    stretches: list[tuple[Place, Span]] = []
    for at in range(*licence):
        if stretches and stretches[-1][0] == places.of[at]:
            stretches[-1] = (places.of[at], (stretches[-1][1][0], at + 1))
        else:
            stretches.append((places.of[at], (at, at + 1)))
    missing = [Run("missing", place, words, (low, low)) for place, words in stretches]
    if low == high:
        return missing
    if all(place != places.inside for place, _ in stretches):
        end = licence[1]
        place = places.added(end)
        if place in ("before", "after") or not stretches:
            return [*missing, Run("added", place, (end, end), file)]
        return [Run("replaced", stretches[0][0], licence, file)]
    # Optional parts at the ends of the gap are missing by themselves.
    first = 1 if stretches[0][0] == "optional" else 0
    last = len(stretches) - (1 if stretches[-1][0] == "optional" else 0)
    terms = stretches[first][1][0], stretches[last - 1][1][1]
    return [
        *missing[:first],
        Run("replaced", places.inside, terms, file),
        *(run._replace(file=(high, high)) for run in missing[last:]),
    ]
