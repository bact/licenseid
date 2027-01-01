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
from collections.abc import Callable, Collection, Iterator, Sequence
from dataclasses import dataclass
from itertools import groupby
from typing import Final, NamedTuple

from licenseid.comparetypes import Kind, Place
from licenseid.templatevars import fill_matches
from licenseid.textcorpus import VarRegion
from licenseid.textmask import chain_pattern, var_chains

#: A matching block: where it starts in the licence and in the file, and its
#: size, in words.
Block = tuple[int, int, int]
Span = tuple[int, int]

# A pattern with a wildcard takes any words there: ".+", ".*", ".{0,5000}",
# and "[^.]+", as normalisation leaves no full stop to end it.
_WILDCARD: Final = re.compile(r"(?<!\\)(?:\.|\[\^[^\]]+\])[*+{]")
# The part the List has for a list mark, "1." or "*": any 20 characters, which
# would take "not" or "Do no evil with it.".
_MARK_PATTERN: Final = ".{0,20}"
_MARK: Final = re.compile(r"[0-9]{1,3}|[a-z]|[ivx]{1,5}")
# Marks that stand together, as "2 1 b", have one letter: two spell "no".
_MAX_MARKS: Final = 3
#: Fewer words than this of an optional part, with as many missing beside
#: them, are a chance match: "You may not use this file." for the appendix of
#: Apache-2.0 ("you may not use this file except in compliance with ...").
FRAGMENT_WORDS: Final = 10
#: A match that starts in the first words of a text is of its title, which a
#: file may shorten. The preamble that can follow is a part like any other.
TITLE_WORDS: Final = 8


class Run(NamedTuple):
    """One difference, in words: *license* words of the List text and the
    *file* words in their place, either of them empty. *behind*: added words
    in an optional part that stand behind the fixed terms, as those ``after``."""

    kind: Kind
    place: Place
    license: Span
    file: Span
    accepted: bool | None = None
    open: bool | None = None
    behind: bool = False


@dataclass(frozen=True)
class Pair:
    """The words of the *licence* and of the *file*, which licence words are
    *optional* (None: not known), the template's replaceable *regions*, and
    the file words with the *ends* of a sentence or paragraph before them.
    *joined* says whether a file word goes on the line and sentence of the
    word before it, *paragraphs* are the file words after an empty line, and
    *next_break* gives the first file word after one that starts a new
    sentence or paragraph on a line of its own (None: not known, or far)."""

    licence: Sequence[str]
    file: Sequence[str]
    optional: Sequence[bool] | None
    regions: Sequence[VarRegion]
    ends: Collection[int] = ()
    joined: Callable[[int], bool] = lambda _: False
    paragraphs: Collection[int] = ()
    next_break: Callable[[int], int | None] = lambda _: None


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


def _optional_shift(pair: Pair, before: Block, after: Block, room: int) -> int | None:
    """How many words, *room* at most, to pass from *before* to *after* so
    that the words missing between them are all optional, or None."""
    start, end = before[0] + before[2], after[0]
    if pair.optional is None or start == end:
        return None
    for shift in range(room + 1):
        if all(pair.optional[start - shift : end - shift]):
            return shift
    return None


def _slid(pair: Pair, before: Block, after: Block) -> Block | None:
    """*after* with all of *before* taken up, if it can be: not where that
    makes terms of missing words that can be read as optional."""
    size = before[2]
    room = _room(pair, before, after)
    if room < size or _optional_shift(pair, before, after, room) is not None:
        return None
    return after[0] - size, after[1] - size, after[2] + size


def _at_sentence(
    pair: Pair, before: Block, after: Block, starts_sentence: Callable[[int], bool]
) -> tuple[Block, Block]:
    """The two blocks with an added run between them moved to start where a
    sentence does, and a missing one to where all its words are optional,
    else as far left as it goes: "a b" left out of "a b a", or "b a"."""
    room = _room(pair, before, after)
    shift = room
    if before[0] + before[2] == after[0]:  # added words
        file_end = before[1] + before[2]
        shifts = [s for s in range(room + 1) if starts_sentence(file_end - s)]
        shift = shifts[0] if shifts else 0
    elif (optional := _optional_shift(pair, before, after, room)) is not None:
        shift = optional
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

    def fill_at_end(self, start: int, stop: int) -> Span | None:
        """The file words in the place of the licence's last words, from
        *start* on: up to the file word *stop*, the next after a break. None
        where :meth:`fill` tells it: the List's words, or its last one, stand
        there, most of them stand after *stop*, or *stop* leaves no word."""
        before = self.of[start - 1]
        if before is None or stop == before + 1 or self.whole(start, len(self.of)):
            return None
        later = [at for at in self.of[start:] if at is not None and at >= stop]
        if 2 * len(later) >= len(self.of) - start or (
            self.of[-1] is not None and not later
        ):
            return None
        return before + 1, stop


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
    letters = [word for word in words if not word.isdigit()]
    return (
        len(words) <= _MAX_MARKS
        and len(letters) <= 1
        and all(_MARK.fullmatch(word) for word in words)
    )


def _stands_apart(pair: Pair, matched: Sequence[int | None], fill: Span) -> bool:
    """Whether the words of *fill* beside and between the *matched* ones, the
    List's own words of the part, are sentences of their own."""
    own = [at for at in matched if at is not None]
    if not own:
        return False
    low, high = fill
    added = [
        (a + 1, b)
        for a, b in zip([low - 1, *own], [*own, high])
        if not _marks(pair.file[a + 1 : b])
    ]
    return bool(added) and all(
        (start == low or start in pair.ends) and (end == high or end in pair.ends)
        for start, end in added
    )


def _name_only(pair: Pair, fill: Span) -> Span:
    """*fill* without its last paragraph where that runs into the terms: the
    "No" of "Copyright 2024 Foo", an empty line, "No permission is"."""
    low, high = fill
    if not pair.joined(high):
        return fill
    return low, max((at for at in pair.paragraphs if low < at < high), default=high)


def _runs_on(pair: Pair, chain: Sequence[VarRegion], fill: Span) -> bool:
    """Whether the last paragraph of *fill* is of a part of *chain*, not of the
    terms: it is the only one, and the parts take it all where one with words
    follows a list mark ("made to Python", "4.", "PSF is" of PSF-2.0), or the
    first parts take the words before it and the others those after it, which no
    cut leaves whole. Words that no part takes, and a paragraph more, are an
    added term."""
    low, high = fill
    breaks = [at for at in pair.paragraphs if low < at < high]
    if len(breaks) != 1:
        return False
    cut = breaks[0]

    def takes(parts: Sequence[VarRegion], words: Span) -> bool:
        own = pair.licence[parts[0].start : max(part.end for part in parts)]
        return _taken(parts, own, pair.file[slice(*words)])[0]

    if _goes_past_a_mark(chain):
        return takes(chain, fill)
    return not takes(chain, (low, cut)) and any(
        takes(chain[:at], (low, cut)) and takes(chain[at:], (cut, high))
        for at in range(1, len(chain))
    )


def _goes_past_a_mark(chain: Sequence[VarRegion]) -> bool:
    """Whether *chain* has a part with words after a list mark that is not
    its first."""
    marks = [at for at, part in enumerate(chain) if part.pattern == _MARK_PATTERN]
    return any(
        0 < at and any(part.end > part.start for part in chain[at + 1 :])
        for at in marks
    )


def _fill(pair: Pair, matches: _Matches, start: int, end: int) -> Span | None:
    """The file words in the place of the licence words *start* to *end*. No
    matched word ends those of the last part of a text, as the name in "of the
    copyright holders" at the end of BSD-2-Clause-Views: its line does."""
    before = matches.of[start - 1] if start else None
    if end == len(pair.licence) and before is not None:
        stop = pair.next_break(before)
        found = None if stop is None else matches.fill_at_end(start, stop)
        if found is not None:
            return found
    return matches.fill(start, end)


def _fills(pair: Pair, matches: _Matches) -> tuple[list[Run], list[tuple[Span, Span]]]:
    """The replaceable parts (step 2): a run for each whose words are not
    the List's own, and the licence and file words that each settles."""
    runs: list[Run] = []
    done: list[tuple[Span, Span]] = []
    for chain in var_chains(pair.regions):
        start, end = chain[0].start, max(region.end for region in chain)
        fill = _fill(pair, matches, start, end)
        if fill is None or (start == end and fill[0] == fill[1]):
            continue
        words = pair.file[slice(*fill)]
        if words != pair.licence[start:end] and not _runs_on(pair, chain, fill):
            fill = _name_only(pair, fill)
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


def without_fragments(pair: Pair, blocks: Sequence[Block]) -> list[Block]:
    """*blocks* without the chance matches in optional parts that the file
    leaves out (FRAGMENT_WORDS): their words are added ones. The title
    (TITLE_WORDS) is left as it is, and so are words that go on from the terms."""
    if pair.optional is None:
        return list(blocks)
    pieces = _cut_by_part(pair.optional, blocks)
    out: list[Block] = []
    text_end = file_end = 0
    for at, (text, file, size) in enumerate(pieces):
        after = pieces[at + 1][0] if at + 1 < len(pieces) else len(pair.licence)
        goes_on = (text, file) == (text_end, file_end)
        few = size < FRAGMENT_WORDS and text >= TITLE_WORDS
        if pair.optional[text] and few and not goes_on:
            low, high = _part(pair.optional, text)
            missing = max(text - max(low, text_end), min(high, after) - text - size)
            if missing >= FRAGMENT_WORDS:
                continue
        out.append((text, file, size))
        text_end, file_end = text + size, file + size
    return out


def _cut_by_part(optional: Sequence[bool], blocks: Sequence[Block]) -> list[Block]:
    """*blocks*, each cut where an optional part starts or ends."""
    out: list[Block] = []
    for text, file, size in blocks:
        cuts = [
            at
            for at in range(1, size)
            if optional[text + at] != optional[text + at - 1]
        ]
        for low, high in zip([0, *cuts], [*cuts, size]):
            out.append((text + low, file + low, high - low))
    return out


def _part(optional: Sequence[bool], at: int) -> Span:
    """The words of the optional part that word *at* is in."""
    low = high = at
    while low and optional[low - 1]:
        low -= 1
    while high < len(optional) and optional[high]:
        high += 1
    return low, high


def _left_out(places: Sequence[Place], matches: _Matches) -> list[bool]:
    """Which words are of an optional part that the file leaves out, whole or
    from its start or end. Words missing from a part it keeps are not: such a
    part can hold terms (that of LGPL-3.0 is the whole GPL-3.0). They have
    matched words of the part on both sides, or are a few at one of its ends.
    The title may be shortened anywhere (TITLE_WORDS)."""
    gone = [
        place == "optional" and matches.of[at] is None
        for at, place in enumerate(places)
    ]
    for start, end in list(_true_spans(gone)):
        kept = [
            0 <= at < len(places)
            and places[at] == "optional"
            and matches.of[at] is not None
            for at in (start - 1, end)
        ]
        few = end - start < FRAGMENT_WORDS
        if start >= TITLE_WORDS and (all(kept) or (few and any(kept))):
            gone[start:end] = [False] * (end - start)
    return gone


def _true_spans(flags: Sequence[bool]) -> Iterator[Span]:
    """The stretches of true *flags*."""
    at = 0
    for flag, group in groupby(flags):
        size = len(list(group))
        if flag:
            yield at, at + size
        at += size


class _Places:
    """Where the words of a licence stand."""

    def __init__(self, pair: Pair, matches: _Matches) -> None:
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
        self.joined = pair.joined
        self.left_out = _left_out(self.of, matches)
        self.kept = [at is not None for at in matches.of]
        # What follows the last fixed word is more of the terms where a name
        # is near (HPND: "and that the name of" a holder "not be used"). In the
        # appendix of Apache-2.0 a name stands farther on.
        tail = self.of[self.last + 1 :]
        self.ends_in_terms = "variable" in tail[:FRAGMENT_WORDS]

    def added(self, licence: Span, file: Span) -> Place:
        """The place of the words *file* that stand where the words *licence*
        (none, for words added between two) are not of the terms. Words on
        the line of the first or last term are part of it: "No permission"."""
        start, end = licence
        around = self.of[max(start - 1, 0) : start] + self.of[end : end + 1]
        if around == ["optional", "optional"] and (
            self.first < end <= self.last or any(map(self.joined, file))
        ):
            return "optional"
        if end <= self.first:
            joins = end == self.first and self.joined(file[1])
            return self.inside if joins else "before"
        if end > self.last:
            # The last words may be replaceable: "in the software" of MIT.
            between = set(self.of[self.last + 1 : start])
            joins = between <= {"variable"} and self.joined(file[0])
            return self.inside if joins else "after"
        return self.inside

    def in_last_terms(self, at: int) -> bool:
        """Whether words added before the licence word *at* stand in terms that
        may be left out (the disclaimer of HPND) and that the file keeps: matched
        words of them on both sides, with only replaceable ones between."""
        if not self.ends_in_terms:
            return False
        before, after = at - 1, at
        while self.of[before] == "variable":
            before -= 1
        while after < len(self.of) and self.of[after] == "variable":
            after += 1
        return after < len(self.of) and all(
            self.of[word] == "optional" and self.kept[word] for word in (before, after)
        )

    def missing(self, licence: Span, file: int) -> list[Run]:
        """A run for each stretch of the words *licence* of one place, missing
        before the *file* word."""
        runs: list[Run] = []
        keys = [(self.of[at], self.left_out[at]) for at in range(*licence)]
        at = licence[0]
        for (place, left_out), group in groupby(keys):
            end = at + len(list(group))
            kind: Kind = "omitted" if left_out else "missing"
            runs.append(Run(kind, place, (at, end), (file, file)))
            at = end
        return runs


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
    places = _Places(pair, matches)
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
    with file words there too, the words of the licence replaced by them."""
    low, high = file
    missing = places.missing(licence, low)
    if low == high:
        return missing
    changed = [
        at
        for at, run in enumerate(missing)
        if run.kind == "missing" and run.place != "variable"
    ]
    if not changed:
        end = licence[1]
        # Never "replaced": in the place of a part left out may be a new term.
        run = Run("added", places.added(licence, file), (end, end), file)
        if run.place == "after" and places.in_last_terms(end):
            run = run._replace(place="optional", behind=True)
        return [*missing, run]
    # Parts left out at the ends of the gap are by themselves.
    first = 1 if missing[0].kind == "omitted" else 0
    last = len(missing) - (1 if missing[-1].kind == "omitted" else 0)
    words = missing[first].license[0], missing[last - 1].license[1]
    terms = any(missing[at].place == places.inside for at in changed)
    return [
        *missing[:first],
        Run("replaced", places.inside if terms else "optional", words, file),
        *(run._replace(file=(high, high)) for run in missing[last:]),
    ]
