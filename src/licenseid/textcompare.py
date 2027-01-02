# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``LicenseDetector.compare()``: every difference between a text and the
List text of one licence, in words, each with its place in both.

It asks another question than the search of whole texts
(``licenseid.wholetexts``: is this text here, within a tolerance?), so it
has no tolerance: what differs after ``normalize_text`` is reported. It never
changes an answer of ``detect()``.

Not told, by design: whether a difference matters; what normalisation folds
(case, punctuation, list numbers, spelling variants); a moved paragraph,
which reads as missing and added.

Every cost is bounded by a count (``textlocate.Budget``), never a clock.
"""

import re
from bisect import bisect_left
from collections.abc import Sequence
from typing import Final

from rapidfuzz.distance import Indel

from licenseid import textlocate
from licenseid.addedclause import COMMONS_CLAUSE, clause_spans
from licenseid.comparetypes import Status, TextComparison, TextRun
from licenseid.database import LicenseDatabase
from licenseid.dbreads import list_texts, snapshot, text_parts
from licenseid.errors import invalid_id_error
from licenseid.normalize import RE_COPYRIGHT_NOTICE
from licenseid.textcorpus import CodedText, CorpusEntry, TextCorpus
from licenseid.textgrams import split_words
from licenseid.textinput import reject_lone_surrogate
from licenseid.textlocate import Budget, LimitReached, Window, build_index, windows
from licenseid.textruns import (
    Block,
    Pair,
    Run,
    Span,
    find_runs,
    settled,
    without_fragments,
)
from licenseid.wordoffsets import PlacedText, placed_text

#: The share of the licence's words, its optional parts left out, that the
#: text must hold to be compared. Under it the runs would say that the text
#: is another one, word by word.
MIN_SHARE: Final = 0.50
#: A block of so few words at either end, further from the next than
#: STRAY_GAP words, is a chance match in the text around the licence.
STRAY_WORDS: Final = 3
STRAY_GAP: Final = 10
# A mark that ends a sentence, or an empty line.
_RE_END: Final = re.compile(r"[.;:](?=\s)|\n[^\w\n]*\n")
# With no word on it: "#" and " * " are the empty lines of a comment.
_RE_EMPTY_LINE: Final = re.compile(r"\n[^\w\n]*\n")
# The rest of a line with no word on it, once for each line.
_RE_LINE_END: Final = re.compile(r"(?<![^\w\n])[^\w\n]*\n")
# What ends a sentence or a comment.
_RE_END_MARK: Final = re.compile(r"[.;:]|\*/|-->|\"\"\"|'''")
#: A name at the end of a text whose line ends no sentence within so many words
#: is not told from the words behind it.
NAME_WORDS: Final = 50


def compare_text(db: LicenseDatabase, text: str, license_id: str) -> TextComparison:
    """*text* compared with the List text of *license_id* (any case).

    Raises :class:`TypeError` for an argument that is no str and
    licenseid.errors.InvalidInputError for a *text* with a lone surrogate or
    a *license_id* the database does not hold."""
    for name, value in (("text", text), ("license_id", license_id)):
        if not isinstance(value, str):
            raise TypeError(f"{name} must be str, not {type(value).__name__}")
    reject_lone_surrogate(text)
    with snapshot(db):
        details = db.get_license_details(license_id)
        if details is None:
            raise invalid_id_error("license_id", license_id)
        found_id = details["license_id"]
        parts = text_parts(db).get(found_id)
        corpus = list_texts(db).source().corpus([found_id])
    result = TextComparison(
        license_id=found_id,
        same_text=[i for i in (parts.same_text if parts else ()) if i != found_id],
        status="no text",
        start=None,
        end=None,
        runs=None,
    )
    entry = corpus.entry(found_id)
    if entry is not None:
        result["status"] = _compare(result, text, entry, corpus)
    return result


def _compare(
    result: TextComparison, text: str, entry: CorpusEntry, corpus: TextCorpus
) -> Status:
    """Fill *result* with the runs of *text* against *entry*."""
    if len(text) > textlocate.MAX_INPUT_CHARS:
        return "too long"
    placed = placed_text(text)
    if len(placed.words) > textlocate.MAX_INPUT_TOKENS:
        return "too long"
    try:
        blocks = _located(entry, corpus.encode(placed.words))
    except LimitReached:
        return "limit reached"
    pair = Pair(
        split_words(entry.text.text),
        placed.words,
        optional_words(entry.text),
        entry.text.regions,
        sentence_ends(text, placed),
        lambda word: joined(text, placed, word),
        sentence_ends(text, placed, _RE_EMPTY_LINE),
        lambda word: next_break(text, placed, word),
    )
    shown = _Shown(text, placed, pair)
    blocks = without_fragments(pair, settled(pair, blocks, shown.starts_sentence))
    if not blocks:
        return "not located"
    runs = find_runs(pair, blocks)
    # A name in the place of the licence's last words ends it. The last block
    # can be one of those words in the text behind the licence.
    end = next(
        (
            run.file[1]
            for run in runs
            if run.kind == "filled" and run.license[1] == len(pair.licence)
        ),
        blocks[-1][1] + blocks[-1][2],
    )
    result["start"], result["end"] = shown.chars((blocks[0][1], end))
    result["runs"] = [shown.run(part) for run in runs for part in shown.parts(run)]
    return "compared"


def optional_words(text: CodedText) -> list[bool] | None:
    """Which words of *text* its template marks optional, or None when that
    is not known (stored codes that failed their check)."""
    if text.optional is None:
        return None
    flags = [False] * len(text.codes)
    for start, end in text.optional:
        flags[start:end] = [True] * (end - start)
    return flags


# ---- where the licence stands ----------------------------------------------


def _located(entry: CorpusEntry, codes: str) -> list[Block]:
    """The blocks of *entry*'s text in the file *codes*, at the place that
    holds most of it, or none under MIN_SHARE."""
    text = entry.text.codes
    left_out = sum(end - start for start, end in entry.text.optional or ())
    needed = MIN_SHARE * (len(text) - left_out)
    if text == codes:
        return [(0, 0, len(text))]
    budget = Budget()
    index = build_index(codes)
    found: list[Window] = []
    for coded in (entry.text, entry.core):
        if coded is not None:
            found += windows(coded.codes, index, len(codes), budget)
    if not found:
        return []
    placed = max(
        (
            (_blocks(text, codes, part, budget), part)
            for part in dict.fromkeys((w.pad_start, w.pad_end) for w in found)
        ),
        key=lambda tried: _matched(tried[0]),
    )
    best = _widened(text, codes, placed, found, budget)
    return best if _matched(best) >= needed else []


def _widened(
    text: str,
    codes: str,
    placed: tuple[list[Block], Span],
    found: Sequence[Window],
    budget: Budget,
) -> list[Block]:
    """The blocks of *placed* (with the span they are in), the windows
    *found* beside it taken in while they hold more of the text: a long
    insertion parts the votes of one copy."""
    best, span = placed
    for window in sorted(found, key=lambda w: abs(w.start - span[0])):
        if _matched(best) == len(text):
            break
        wider = min(span[0], window.pad_start), max(span[1], window.pad_end)
        if wider == span or wider[1] - wider[0] > 3 * len(text) + 1000:
            continue
        blocks = _blocks(text, codes, wider, budget)
        if _matched(blocks) > _matched(best) + len(text) // 20:
            best, span = blocks, wider
    return best


def _matched(blocks: Sequence[Block]) -> int:
    """How many words *blocks* match."""
    return sum(size for _, _, size in blocks)


def _blocks(text: str, codes: str, span: Span, budget: Budget) -> list[Block]:
    """The matching blocks of *text* in the *span* of *codes*, chance matches
    at its ends left out."""
    start, end = span
    budget.charge_word_cells(len(text) * (end - start))
    ops = Indel.editops(text, codes[start:end])
    blocks = [(b.a, b.b + start, b.size) for b in ops.as_matching_blocks() if b.size]
    while len(blocks) > 1 and _stray(blocks[0], blocks[1], blocks[0]):
        del blocks[0]
    while len(blocks) > 1 and _stray(blocks[-2], blocks[-1], blocks[-1]):
        del blocks[-1]
    return blocks


def _stray(before: Block, after: Block, edge: Block) -> bool:
    """Whether *edge*, the first or last of two blocks, is a chance match."""
    gap = after[1] - before[1] - before[2]
    return edge[2] <= STRAY_WORDS and gap > STRAY_GAP


def sentence_ends(
    text: str, placed: PlacedText, end: re.Pattern[str] = _RE_END
) -> frozenset[int]:
    """The words of *placed* with an *end* (of a sentence, or an empty line)
    between them and the word before. None known in HTML."""
    spans = placed.spans or []
    return frozenset(
        word
        for word in range(1, len(spans))
        if end.search(text, spans[word - 1][1], spans[word][0])
    )


def next_break(text: str, placed: PlacedText, word: int) -> int | None:
    """The first word of *placed* after *word* that comes after an empty line
    or a line that ends a sentence or a comment, not after a full stop within
    a line ("J. Random Hacker") or before a comma ("Foo, Inc.,"); the number
    of words where the text ends first. None past NAME_WORDS words, and in
    HTML."""
    spans = placed.spans
    if spans is None:
        return None
    for at in range(word + 1, min(word + NAME_WORDS + 2, len(spans))):
        gap = text[spans[at - 1][1] : spans[at][0]]
        gap = gap.replace("\r\n", "\n").replace("\r", "\n")
        for found in _RE_LINE_END.finditer(gap):
            tail = found[0]
            if found.start() or (_RE_END_MARK.search(tail) and "," not in tail):
                return at
    return len(spans) if len(spans) <= word + NAME_WORDS + 1 else None


def joined(text: str, placed: PlacedText, word: int) -> bool:
    """Whether the *word* of *placed* goes on the line and sentence of the
    word before it. Not known in HTML: no."""
    spans = placed.spans
    if spans is None or not 0 < word < len(spans):
        return False
    between = text[spans[word - 1][1] : spans[word][0]]
    return not any(mark in between for mark in "\n\r.;:")


# ---- the runs as the caller sees them --------------------------------------


def _is_around(run: Run) -> bool:
    """Whether *run* stands before or behind the fixed terms, where words can
    be a copyright notice."""
    return run.place in ("before", "after") or run.behind


class _Shown:
    """Runs of words as runs of the *text* the caller gave."""

    def __init__(self, text: str, placed: PlacedText, pair: Pair) -> None:
        self.text = text
        self.placed = placed
        self.pair = pair
        self.notices = (
            [found.span() for found in RE_COPYRIGHT_NOTICE.finditer(text)]
            if placed.spans is not None
            else []
        )
        self.notice_starts = [start for start, _ in self.notices]
        self.clauses = clause_spans(pair.file)

    def chars(self, words: Span) -> tuple[int | None, int | None]:
        """Where file *words* start and end in the text; for none, the point
        after the word before."""
        spans = self.placed.spans
        if spans is None:
            return None, None
        start, end = words
        if start == end:
            at = spans[start - 1][1] if start else 0
            return at, at
        return spans[start][0], spans[end - 1][1]

    def starts_sentence(self, word: int) -> bool:
        """Whether a line or a sentence starts at the file's *word*."""
        spans = self.placed.spans
        if spans is None or not 0 < word < len(spans):
            return word == 0
        return not joined(self.text, self.placed, word)

    def _notice(self, word: int) -> int | None:
        """The copyright notice the file's *word* is in, by number."""
        spans = self.placed.spans
        if spans is None:
            return None
        start, end = spans[word]
        at = bisect_left(self.notice_starts, end) - 1
        return at if at >= 0 and start < self.notices[at][1] else None

    def _clause(self, words: Span) -> str | None:
        """The clause that any of the file *words* belong to."""
        start, end = words
        held = any(start < high and low < end for low, high in self.clauses)
        return COMMONS_CLAUSE if held and start < end else None

    def parts(self, run: Run) -> list[Run]:
        """*run*, words around the licence cut where a copyright notice
        starts or ends."""
        if run.kind != "added" or not _is_around(run):
            return [run]
        low, high = run.file
        cuts = [low]
        cuts += [
            word
            for word in range(low + 1, high)
            if (self._notice(word) is None) != (self._notice(word - 1) is None)
        ]
        return [run._replace(file=part) for part in zip(cuts, [*cuts[1:], high])]

    def run(self, run: Run) -> TextRun:
        """*run* as the caller sees it."""
        start, end = self.chars(run.file)
        words = self.pair.file[slice(*run.file)]
        licence = self.pair.licence[slice(*run.license)]
        return TextRun(
            kind=run.kind,
            place=run.place,
            start=start,
            end=end,
            file_text=None if start is None else self.text[start:end],
            file_words=" ".join(words) or None,
            license_text=" ".join(licence) or None,
            # Never among the terms, nor where words of the licence are
            # missing: a term that speaks of copyright is no notice.
            copyright=bool(words)
            and (run.kind == "filled" or _is_around(run))
            and (run.kind == "filled" or not licence)
            and all(self._notice(word) is not None for word in range(*run.file)),
            accepted=run.accepted,
            open=run.open,
            clause=self._clause(run.file),
        )
