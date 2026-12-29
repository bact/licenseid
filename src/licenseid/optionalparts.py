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
    parts: list[int] = []  # the optional part each word is in, 0 for none
    part = opened = 0
    for token in split_words(normalize_text(marked)):
        if token == _BEGIN:
            part = opened = opened + 1
        elif token == _END:
            part = 0
        else:
            words.append(token)
            parts.append(part)
    matched = token_matches(words, stored)
    if matched is None:
        return None
    known = [(at, part) for at, part in zip(matched, parts) if at >= 0]
    flags = [False] * len(stored)
    for at, part in known:
        flags[at] = part > 0
    # A stored word the template lacks is optional only within one such part.
    for (low, before), (high, after) in itertools.pairwise(known):
        if before == after > 0:
            flags[low:high] = [True] * (high - low)
    return flags


def optional_spans(text: str, templates: Iterable[str]) -> tuple[Span, ...] | None:
    """The token ranges of the normalised *text* that every one of
    *templates* (those of a same-text group) marks optional, or None when
    there is none or one cannot be read: not known, which is not the same as
    no optional part."""
    words = split_words(text)
    read = [optional_flags(template, words) for template in templates]
    shared = [flags for flags in read if flags is not None]
    if not read or len(shared) < len(read):
        return None
    spans: list[Span] = []
    for at, marks in enumerate(zip(*shared)):
        if all(marks) and spans and spans[-1][1] == at:
            spans[-1] = (spans[-1][0], at + 1)
        elif all(marks):
            spans.append((at, at + 1))
    return tuple(spans)
