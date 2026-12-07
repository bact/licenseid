# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""When a marker's confidence floor speaks for the whole input.

A marker of confidence ``c`` (a GPL notice, a ``License:`` field, the BSD
clauses) sets a candidate's score to at least ``0.95c``
(``licenseid.similarity.calculate_final_score``): so a notice or a pointer
answers for a file. In a file of several licence texts the marker reads one
of them: Pillow's ``LICENSE``, eleven texts with a GPL notice in one, answered
GPL-2.0-or-later.

So the floor stays unless the input is longer than the marker's licence text
(coverage above :data:`MAX_WHOLE_COVERAGE`) and the whole-text search
(``licenseid.textcandidates``, the search of ``TEXTS``) finds texts
that are not all the marker's (its same-text group, an ``-only`` or
``-or-later`` twin or a deprecated ID's replacement included, an exception
dropped). Then the candidate keeps the additive boost only, and every
candidate whose licence is in none of the texts found is held back (dropped
from the ranking): with the floor gone, a look-alike the file does not hold
(Sleepycat for a BSD-3-Clause text and a BSD-2-Clause text) would answer.

The rule acts only on positive evidence: a search that finds nothing (a text
it cannot confirm, such as a BSD-3-Clause text with a copyright block inside)
keeps the floor, as before. The search runs at most once per input, only
where a floor binds above that coverage, in every output (terse ``detect``,
``is-*``, ``is_*()`` too), so each gives the same answer as ``-v``.
Measured in ``working-docs/implementation/whole-texts.md``.

An MPL notice (``licenseid.mplheaders``) is half an answer beside another
licence's text, as beside its name, also where the text is edited and the
search finds none: where the input holds half of the grams of a text that is
not the notice's (``gramselect.is_held``, the share of a text the search
reads), nothing answers (:func:`notice_beside_texts`). In
the 242 files of roadmap item 69 where a notice gives a marker, the most of
another text held is 0.065; a Zlib text with one sentence changed is 0.86.
"""

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Final

from licenseid.database import LicenseDatabase
from licenseid.listlookup import fold_case
from licenseid.mplheaders import mpl_notice
from licenseid.textnames import search_id, text_groups
from licenseid.types import InternalMatch

if TYPE_CHECKING:  # firsttext imports both
    from licenseid.textcandidates import TextCandidates

__all__ = [
    "MAX_WHOLE_COVERAGE",
    "doubt_floors",
    "floor_doubted",
    "found_in",
    "notice_beside_texts",
]

#: The top of the band in which an input is about the whole licence text
#: (the coverage bonus of ``licenseid.similarity``): above it, the input is
#: longer than the text and may hold others.
MAX_WHOLE_COVERAGE: Final = 1.05
#: The fewest grams of another licence's text an input holds for an MPL notice
#: beside it to give way: about two sentences. One sentence holds a short
#: text's half (HIDAPI, 10 of 20); FSFAP, the shortest text measured, 33.
MIN_HELD_GRAMS: Final = 30


def _row_key(marker_id: str) -> str:
    """The folded ID of the licence row *marker_id* names: without its
    exception, a deprecated ID as its replacement."""
    return fold_case(search_id(marker_id))


def _is_text_of(row: str, key: str, groups: Mapping[str, Sequence[str]]) -> bool:
    """Whether the text of *row* is that of the licence row *key* names."""
    return any(fold_case(member) == key for member in groups.get(row) or (row,))


def floor_doubted(
    rows: Sequence[str] | None,
    marker_id: str,
    groups: Mapping[str, Sequence[str]],
) -> bool:
    """Whether the whole texts found, the row IDs *rows* (None or empty:
    none), include one that is not the text of *marker_id*. *groups* has the
    licences with one text of each ID that shares it (an ID not in it is
    alone)."""
    if not rows:
        return False
    key = _row_key(marker_id)
    return not all(_is_text_of(row, key, groups) for row in rows)


def found_in(
    rows: Sequence[str] | None,
    license_id: str,
    groups: Mapping[str, Sequence[str]],
) -> bool:
    """Whether one of the whole texts found, *rows* and *groups* as for
    :func:`floor_doubted`, is the text of *license_id*."""
    key = _row_key(license_id)
    return any(_is_text_of(row, key, groups) for row in rows or ())


def _search(
    db: LicenseDatabase, texts: "TextCandidates", marker_id: str
) -> tuple[list[str] | None, dict[str, tuple[str, ...]]]:
    """The row IDs of the texts the input of *texts* holds whole (None: none,
    or an input too short or too long to search), and the same-text group of
    each. *marker_id* wins a tie, as an answer does in ``TEXTS``."""
    found = texts.found(search_id(marker_id))
    if found is None:
        return None, {}
    return found.rows, text_groups(db, found.rows)


def doubt_floors(
    ranked: Sequence[InternalMatch], texts: "TextCandidates", db: LicenseDatabase
) -> list[InternalMatch]:
    """*ranked* (scored, not yet sorted), each match's floor lift taken back
    where :func:`floor_doubted` says the input holds other licence texts and
    its coverage is above :data:`MAX_WHOLE_COVERAGE`. Where one is taken
    back, only the matches :func:`found_in` the texts found are kept. The
    search of the input (*texts*) runs once, at the first such match."""
    found: tuple[list[str] | None, dict[str, tuple[str, ...]]] | None = None
    doubted = False
    for match in ranked:
        lift = match.get("floor_lift", 0.0)
        if lift <= 0.0 or match["coverage"] <= MAX_WHOLE_COVERAGE:
            continue
        if found is None:
            found = _search(db, texts, match["license_id"])
        if floor_doubted(found[0], match["license_id"], found[1]):
            match["score"] -= lift
            del match["floor_lift"]
            doubted = True
    if found is None or not doubted:
        return list(ranked)
    rows, groups = found
    return [m for m in ranked if found_in(rows, m["license_id"], groups)]


def notice_beside_texts(
    ranked: Sequence[InternalMatch],
    texts: "TextCandidates",
    text: str,
    db: LicenseDatabase,
) -> list[InternalMatch]:
    """*ranked*, or nothing beside an MPL notice
    (``licenseid.mplheaders.mpl_notice``) where *text* holds another
    licence's notice (a GNU one, as in Mozilla's tri-licence, or another MPL
    version), or :data:`MIN_HELD_GRAMS` and half of the grams of another
    licence's text (``TextCandidates.held``), whether the notice is alone or
    not: two licences, of which neither is the answer. Not the held text
    either: a disclaimer pasted alone is half of ``0BSD``, and the near
    copies of the notice (``MPL-1.0`` beside an MPL-1.1 notice) would answer
    for it."""
    notice = mpl_notice(text)
    if notice is None:
        return list(ranked)
    if notice.other:
        return []
    held = texts.held(MIN_HELD_GRAMS)
    if not held or not floor_doubted(held, notice.license_id, text_groups(db, held)):
        return list(ranked)
    return []
