# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The result of ``compare()``: how a text differs from one List text."""

from typing import Literal, TypeAlias, TypedDict

#: What a run is: words of the licence the text lacks, words it adds, both at
#: one place, the words in a replaceable part of the licence's template, or
#: an optional part left out, whole or from its start or end.
Kind: TypeAlias = Literal["missing", "added", "replaced", "filled", "omitted"]
#: Where a run stands: before, within or after the terms, in a part the
#: template marks optional or replaceable, or within a text whose optional
#: parts are not known (so "inside or optional").
Place: TypeAlias = Literal[
    "before", "inside", "optional", "variable", "after", "unknown"
]
Status: TypeAlias = Literal[
    "compared", "too long", "limit reached", "not located", "no text"
]


class TextRun(TypedDict):
    """One difference. ``start`` and ``end`` are code points of the text as
    given (an empty range for a missing or omitted run; None for HTML, whose positions
    are not known) and ``file_text`` is what stands there. ``file_words``
    and ``license_text`` are the two sides normalised, None on a side with no
    word. ``copyright``: a copyright notice, as a bounded pattern reads it.
    For a filled run, ``accepted`` says whether the template's pattern takes
    the words and ``open`` whether it takes any words at all, so that a
    restriction may stand there; None for other runs. ``clause``: the known
    clause added to the licence (``Commons-Clause-1.0``) that words of the run
    belong to, where the file holds its whole text, which can go over several
    runs; else None."""

    kind: Kind
    place: Place
    start: int | None
    end: int | None
    file_text: str | None
    file_words: str | None
    license_text: str | None
    copyright: bool
    accepted: bool | None
    open: bool | None
    clause: str | None


class TextComparison(TypedDict):
    """A text compared with the List text of ``license_id``. ``same_text``:
    the other IDs of that very text. ``start`` and ``end``: where the licence
    stands in the text. ``runs``: every difference, in order; None unless
    ``status`` is ``compared``, and an empty list for no difference."""

    license_id: str
    same_text: list[str]
    status: Status
    start: int | None
    end: int | None
    runs: list[TextRun] | None
