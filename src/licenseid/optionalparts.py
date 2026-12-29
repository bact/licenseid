# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Where the optional parts of a licence template sit in its stored text.

A template marks what a copy may leave out (a title, an appendix) as
``<<beginOptional>>..<<endOptional>>`` (SPDX matching guidelines B.3.4). A
database keeps those parts as token ranges of the normalised text
(``textcorpus.CodedText.optional``), so that ``compare()`` tells a missing
title from a missing term.

They are found as the variable parts are (``licenseid.templatevars``): the
template is rendered with a sentinel word at each end of an optional part,
normalised as the stored text was, and its tokens are aligned to the stored
ones. A stored word that no optional word matches is a term (fail closed).
"""

import itertools
from collections.abc import Iterable, Sequence

from licenseid.coretext import Piece
from licenseid.normalize import normalize_text
from licenseid.templatevars import render_pieces, token_matches
from licenseid.textcorpus import Span
from licenseid.textgrams import split_words

# No List text holds them, and normalisation keeps them as they are.
_BEGIN = "qqoptopenqq"
_END = "qqoptcloseqq"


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


def _marked(piece: Piece, line_start: bool) -> str:
    """*piece* with a sentinel where an outermost optional part opens or
    closes."""
    if piece.kind in ("plain", "text"):
        return piece.text
    if piece.kind == "var":
        return f"{piece.text} " if line_start else f" {piece.text} "
    if piece.kind == "begin" and piece.depth == 1:
        return f" {_BEGIN} "
    if piece.kind == "end" and piece.depth == 0:
        return f" {_END} "
    return " "  # a part within an optional part: a word boundary


def optional_flags(template: str, stored: Sequence[str]) -> list[bool] | None:
    """Which of the *stored* tokens *template* marks optional, or None when
    it cannot be read."""
    marked = render_pieces(template, _marked)
    if marked is None:
        return None
    words: list[str] = []
    marks: list[bool] = []
    inside = False
    for token in split_words(normalize_text(marked)):
        if token in (_BEGIN, _END):
            inside = token == _BEGIN
        else:
            words.append(token)
            marks.append(inside)
    matched = token_matches(words, stored)
    if matched is None:
        return None
    flags: list[bool | None] = [None] * len(stored)
    for at, mark in zip(matched, marks):
        if at >= 0:
            flags[at] = mark
    # A stored word the template lacks is optional only within such a part.
    known = [at for at, mark in enumerate(flags) if mark is not None]
    for low, high in itertools.pairwise(known):
        if flags[low] and flags[high]:
            flags[low:high] = [True] * (high - low)
    return [mark is True for mark in flags]


def optional_spans(text: str, templates: Iterable[str]) -> tuple[Span, ...] | None:
    """The token ranges of the normalised *text* that every one of
    *templates* (those of a same-text group) marks optional, or None when
    none can be read: not known, which is not the same as none."""
    words = split_words(text)
    shared: list[bool] | None = None
    for template in templates:
        flags = optional_flags(template, words)
        if flags is not None:
            shared = (
                flags if shared is None else [a and b for a, b in zip(shared, flags)]
            )
    if shared is None:
        return None
    spans: list[Span] = []
    for at, mark in enumerate(shared):
        if mark and spans and spans[-1][1] == at:
            spans[-1] = (spans[-1][0], at + 1)
        elif mark:
            spans.append((at, at + 1))
    return tuple(slide_missing(words, spans))
