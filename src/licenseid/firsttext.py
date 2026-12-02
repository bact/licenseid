# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A text answer stands in a file of several licence texts only when its text
comes first (roadmap item 59).

``detect()`` ranks one licence per input, so in a file that holds several
List texts the longest one wins on similarity: numpy's ``LICENSE.txt``, its
BSD-3-Clause text and then the bundled runtime texts, answered
``GPL-3.0-only``. By habit a licence file gives the project's own text first
and the bundled ones after it. So when the top result is a text match of an
input of :data:`licenseid.textnames.MIN_TOKENS` tokens or more, the
whole-text search of the input (``licenseid.textcandidates``, the search of
``TEXTS``) is asked for that answer, and where it finds the texts of two or
more same-text groups, the results stand only when the first text found is
the answer's
(``licenseid.markerfloor.found_in``: its same-text group, a deprecated ID's
replacement, an exception dropped). Otherwise there is no answer
(``REASON=several texts`` on the CLI record).

The rule only refuses, never makes an answer, and acts only on positive
evidence: no text found, or the texts of one group, keep the results. A
coverage gate would miss a short text before a long one (MIT, then the
GPL-3.0: the top's coverage is about 1.03), so there is none. An exact answer
is the whole input, one text, and is not searched.

The search runs whatever ``licenseid.textnames.skipped`` says, so terse
``detect``, ``is-*`` and ``is_*()`` give the answer ``-v`` gives; its result
is handed on to ``licenseid.textnames.held_texts``, so ``TEXTS`` costs no
second search. Measured in ``working-docs/implementation/whole-texts.md``.

The same search gives the first text a floor (:func:`with_floor`, roadmap
item 82). Similarity is measured on the whole input, so a file that holds
more than its first text (mdurl's ``LICENSE``: the MIT text, then a second
grant) scored that text under any threshold, though the search found it
whole. Where the top result is the first text found, its score is at least
the fit of the span found. Not where another text shares more word 3-grams
with the input than that one (``licenseid.gramselect.guarded``, the guard
of the narrowing): a fragment of a text that holds another one whole. Nor
where the input names another licence, or a span that names nothing comes
before the text.
Measured in ``working-docs/implementation/whole-text-first.md``.
"""

from collections.abc import Iterable, Mapping, Sequence
from typing import TYPE_CHECKING

from licenseid.database import LicenseDatabase
from licenseid.gramselect import guarded
from licenseid.markerfloor import found_in
from licenseid.ranking import ranking_key
from licenseid.textcandidates import TextCandidates
from licenseid.textnames import search_id, text_groups
from licenseid.types import CandidateMatch, InternalMatch, RawMatch
from licenseid.wholetexts import Found

if TYPE_CHECKING:
    from licenseid.markers import MarkerDetector

__all__ = ["first_stands", "settle_texts", "with_floor"]


def with_floor(
    ranked: list[InternalMatch],
    texts: TextCandidates,
    markers: "MarkerDetector",
    popular: bool,
    named: Iterable[CandidateMatch] = (),
) -> list[InternalMatch]:
    """*ranked* (best first, changed in place), each licence of the first
    whole text of the input scoring at least the fit of the span found
    (``Found.fit``), sorted again by ``ranking.ranking_key(popular)``.

    Only where the top is a text match, not exact, of the first text the
    search of *texts* finds, no other text shares more than 1.1 times its
    grams with the input (``gramselect.guarded``), and the input names no
    other licence (*named*, the candidates *markers* read from it: a notice,
    a ``License:`` line): a text beside a statement of another licence does
    not answer for the file, as a notice does not beside another text
    (``licenseid.markerfloor``). A licence the text itself names (the GNU
    Affero GPL in the GNU GPL 3.0) is no other one. A score that changed
    keeps its similarity and coverage: they are measured on the whole
    input."""
    top = ranked[0] if ranked else None
    if top is None or top["method"] != "text" or top["exact"]:
        return ranked
    found = texts.found(search_id(top["license_id"]))
    if found is None or found.fit <= top["score"]:
        return ranked
    first = [found.first]
    groups = text_groups(markers.db, first)
    if not found_in(first, top["license_id"], groups):
        return ranked
    if guarded(texts.table.rows, groups.get(found.first) or first):
        return ranked
    if _names_another(named, found.first, groups, markers):
        return ranked
    for match in ranked:
        if match["score"] < found.fit and found_in(first, match["license_id"], groups):
            match["score"] = found.fit
    ranked.sort(key=ranking_key(popular))
    return ranked


def _names_another(
    named: Iterable[CandidateMatch],
    first: str,
    groups: Mapping[str, Sequence[str]],
    markers: "MarkerDetector",
) -> bool:
    """Whether *named*, the licences the markers read from an input, has
    one that is neither a licence of the text *first* (*groups*) nor one
    that text names itself: the markers of its stored text, read only where
    there is such a licence."""
    others = {
        mark["license_id"]
        for mark in named
        if not found_in([first], mark["license_id"], groups)
    }
    if not others:
        return False
    own = markers.detect(markers.db.get_search_text(first))
    return not others <= {mark["license_id"] for mark in own}


def first_stands(
    found: Found | None, answer_id: str, groups: Mapping[str, Sequence[str]]
) -> bool:
    """Whether the answer *answer_id* stands by the whole texts *found*:
    they are of one same-text group at most, or the first of them is the
    text of *answer_id*. *groups* has the licences with one text of each
    row found (a row not in it is alone)."""
    if found is None or len(found.rows) < 2:
        return True
    return found_in([found.first], answer_id, groups)


def settle_texts(
    settled: list[RawMatch | InternalMatch], texts: TextCandidates, db: LicenseDatabase
) -> tuple[list[RawMatch | InternalMatch], Found | None]:
    """*settled*, or no results where :func:`first_stands` refuses its top,
    and the search of *texts* made (None: none made, or nothing found). Only
    a top that is a text match, not exact, of an input of ``MIN_TOKENS``
    tokens or more is searched."""
    top = settled[0] if settled else None
    if top is None or top["method"] != "text" or top["exact"]:
        return settled, None
    answer = top["license_id"]
    found = texts.found(search_id(answer))
    if found is None:
        return settled, None
    stands = first_stands(found, answer, text_groups(db, [found.first]))
    return (settled if stands else []), found
