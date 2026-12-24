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

One text found of another licence than the answer's refuses it too,
unless that text explains less of the input than another candidate
(``gramselect.guarded``): python-dateutil's ``LICENSE``, an Apache-2.0
notice before the whole BSD-3-Clause text, answered ``Apache-2.0``, half of
what it grants. The rule only refuses, never makes an answer, and acts
only on positive evidence: no text found, or one text of the answer's
group, keeps the results. A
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
where the input names another licence (a candidate of the markers, or the
value of a licence field as ``resolve()`` reads it), or a span that names
nothing comes before the text. The floor lifts the licences of the text by
one amount, so it never changes their order: the member of a same-text group
that the input declares (``License: GPL-3.0-or-later``) stays the answer.
Measured in ``working-docs/implementation/whole-text-first.md``.
"""

from collections.abc import Iterable, Mapping, Sequence
from typing import TYPE_CHECKING, Final, NamedTuple

from licenseid.database import LicenseDatabase
from licenseid.exceptiontexts import exception_beside
from licenseid.gramselect import guarded
from licenseid.idoptions import excluded_ids
from licenseid.listlookup import fold_case
from licenseid.markerfloor import found_in
from licenseid.normalize import normalize_text
from licenseid.ranking import ranking_key, tied
from licenseid.ruleread import detect_read
from licenseid.shorttext import SHORT_TEXT_WORDS
from licenseid.textcandidates import TextCandidates
from licenseid.textnames import search_id, text_groups
from licenseid.textties import tied_with_another
from licenseid.types import CandidateMatch, InternalMatch, RawMatch
from licenseid.wholetexts import Found

if TYPE_CHECKING:
    from licenseid.markers import MarkerDetector
    from licenseid.types import DetectOptions

__all__ = ["Stated", "first_stands", "settle_texts", "with_floor"]


class Stated(NamedTuple):
    """What an input says of its licence beside its texts: *marks*, the
    candidates the markers read from it (a notice, a ``License:`` line, a
    heading, a mention), and *text*, the input as written, whose licence
    fields are read only where a floor would be given."""

    marks: Sequence[CandidateMatch] = ()
    text: str = ""


_NOTHING: Final = Stated()


def with_floor(
    ranked: list[InternalMatch],
    texts: TextCandidates,
    markers: "MarkerDetector",
    stated: Stated = _NOTHING,
) -> list[InternalMatch]:
    """*ranked* (best first, changed in place), the licences of the first
    whole text of the input lifted so that the top scores the fit of the
    span found (``Found.fit``), sorted again by
    ``ranking.ranking_key``. One lift for all of them, none above
    the fit: the order among the licences of one text stays as the tiers
    gave it, so a member the input declares is not replaced by its twin.

    Only where the top is a text match, not exact, of the first text the
    search of *texts* finds, no other text shares more than 1.1 times its
    grams with the input (``gramselect.guarded``), and the input names no
    other licence (*stated*: the candidates *markers* read from it, a notice
    or a ``License:`` line, and the values of its licence fields): a text
    beside a statement of another licence does not answer for the file, as a
    notice does not beside another text (``licenseid.markerfloor``). A
    licence the text itself names (the GNU Affero GPL in the GNU GPL 3.0) is
    no other one. A score that changed keeps its similarity and coverage:
    they are measured on the whole input."""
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
    of_text = [m for m in ranked if found_in(first, m["license_id"], groups)]
    # Licences of the text that tie with the top are settled after this
    # (the tie-breaker, the variant): none of them is known to answer yet.
    first_alone = not any(tied(top["score"], m["score"]) for m in of_text[1:])
    answer = top["license_id"] if first_alone else None
    if _names_another(stated.marks, found.first, groups, markers) or _declares_another(
        stated.text, found, answer, markers
    ):
        return ranked
    # One lift for the text's licences, so the order among them stays: the
    # member a marker put first (a declared ``-or-later``) is still first.
    top_score = top["score"]
    for match in of_text:
        if match["score"] < found.fit:
            under_top = top_score - match["score"]
            match["score"] = min(found.fit, found.fit - under_top)
    ranked.sort(key=ranking_key())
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


def _declares_another(
    text: str, found: Found, answer: str | None, markers: "MarkerDetector"
) -> bool:
    """Whether a licence field of *text* (``MarkerDetector.field_values``:
    ``License: Apache 2.0``, ``Licence = ...``) declares something else than
    *answer*, the top result, which the floor would make the answer (None:
    licences of the text tie for it, so any licence a field names may be
    another than the one that answers). The
    markers make a candidate of a field only where its value is one List ID
    or name; here ``resolve()``, the reader of a declared value, reads each:
    a name, a URL, an expression. A value it cannot read counts as another
    licence, since nothing says it is this one (``License: Commercial``). A
    field a text *found* holds itself (the ``Licence: this Licence.`` of the
    EUPL) is that text's, not the input's declaration: its words,
    normalised, are in the stored text."""
    own: list[str] | None = None
    for field, value in markers.field_values(text):
        if _declares(value, answer, markers.db):
            continue
        if own is None:
            own = [markers.db.get_search_text(row) for row in found.rows]
        words = normalize_text(field)
        if not any(words in held for held in own):
            return True
    return False


def _declares(value: str, answer: str | None, db: LicenseDatabase) -> bool:
    """Whether the field value *value* declares nothing, or the licence
    *answer* and no other. Nothing: no letter or digit (a rule under a
    heading), or ``SHORT_TEXT_WORDS`` words or more, which is text and no
    declared value (as for Tier 0). Else each operand of the expression
    ``resolve()`` reads must be *answer* itself: another member of its
    same-text group (the ``-or-later`` of an ``-only`` top), or the licence
    ``WITH`` an exception, is another licence, which no floor may replace.
    Read as ``detect()`` reads a declared value (``ruleread.detect_read``):
    the List name of a deprecated ID declares none here."""
    if not any(char.isalnum() for char in value):
        return True
    if len(value.split()) >= SHORT_TEXT_WORDS:
        return True
    read = detect_read(db, value)
    if read["expression"] is None:
        return False
    named = [operand["expression"] for operand in read["operands"]]
    return answer is not None and all(
        licence is not None and fold_case(licence) == fold_case(answer)
        for licence in named or [None]
    )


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
    settled: list[RawMatch | InternalMatch],
    texts: TextCandidates,
    db: LicenseDatabase,
    options: "DetectOptions | None" = None,
    marks: Sequence[CandidateMatch] = (),
) -> tuple[list[RawMatch | InternalMatch], Found | None]:
    """*settled*, or no results where another licence's text fits as well
    as its top (``textties.tied_with_another``, with the *marks* the markers
    read from the input), :func:`first_stands` refuses
    its top, the one text found is another licence's
    (:func:`_beside_one_text`; not one the ``exclude`` of *options* names),
    or an exception text lies right beside the first text found
    (``exceptiontexts.exception_beside``), and the search of *texts* made
    (None: none made, or nothing found). Only
    a top that is a text match, not exact, of an input of ``MIN_TOKENS``
    tokens or more is searched."""
    top = settled[0] if settled else None
    if top is None or top["method"] != "text" or top["exact"]:
        return settled, None
    answer = top["license_id"]
    found = texts.found(search_id(answer))
    # A tie: the sort, not the text, picked the top.
    if tied_with_another(settled, db, marks, texts.norm_input):
        return [], found
    if found is None:
        return settled, None
    groups = text_groups(db, [found.first])
    excluded = excluded_ids((options or {}).get("exclude", []))
    stands = (
        first_stands(found, answer, groups)
        and not _beside_one_text(found, answer, groups, texts, excluded)
        and not exception_beside(db, found, found.first, texts.norm_input)
    )
    return (settled if stands else []), found


def _beside_one_text(
    found: Found,
    answer: str,
    groups: Mapping[str, Sequence[str]],
    texts: TextCandidates,
    excluded: frozenset[str],
) -> bool:
    """Whether the one text *found* is another licence's than *answer*'s and
    explains the input as well as any text does (``gramselect.guarded`` is
    false): the input holds that licence whole and only resembles the
    answer's, half of what it grants (python-dateutil's ``LICENSE``: an
    Apache-2.0 notice, then the BSD-3-Clause text). A fragment of the
    answer's own text that holds the found one (OpenSSH's text holds a BSD
    text) shares more grams with the input: the answer stands."""
    first = [found.first]
    if found_in(first, answer, groups):
        return False
    # The caller excluded that licence: its text found says nothing more.
    if any(fold_case(i) in excluded for i in groups.get(found.first) or first):
        return False
    return not guarded(texts.table.rows, groups.get(found.first) or first)
