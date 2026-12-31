# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The result of ``detect()`` for a choice of licences an input states
(roadmap item 91): ``choiceanswer`` decides it on the database's texts, and
this module makes the result, as ``resolve()`` writes its expression
(``ruleread.detect_read``)."""

import re
from collections.abc import Callable
from typing import TYPE_CHECKING, Final

from licenseid.choiceanswer import Choice, Held, choice_of, shares_words
from licenseid.choicecode import first_line_of, header_of, states_terms, words_after
from licenseid.choicelines import (
    FOREWORD_REACH,
    MARKS,
    copyright_line,
    without_alternative,
)
from licenseid.choicelinks import plain_choice
from licenseid.choicenames import is_gnu
from licenseid.choicenotice import (
    both_apply,
    tells_of_a_licence,
)
from licenseid.dbreads import list_flags
from licenseid.exceptiontexts import input_exceptions
from licenseid.gramselect import passes
from licenseid.listlookup import fold_case
from licenseid.normalize import normalize_text
from licenseid.plusoperator import grant_stem
from licenseid.resolvefirst import match_of
from licenseid.retrieval import filters_of, text_candidates
from licenseid.ruleread import detect_read
from licenseid.shorttext import SHORT_TEXT_WORDS
from licenseid.textgrams import gram_strings
from licenseid.textnames import input_texts
from licenseid.variants import DEFAULT, warn_guess

if TYPE_CHECKING:
    from licenseid.database import LicenseDatabase
    from licenseid.matchcontext import MatchContext
    from licenseid.types import InternalMatch, LicenseFlags, RawMatch, Variant

__all__ = ["choice_result", "held_round_alternative", "list_name", "short_choice"]

# A sentence of this many words or more shares a word 3-gram with the
# licence text it is part of.
_SENTENCE_WORDS: Final = 4
# Words of terms before a licence text ("Commercial licenses:", "Other
# licensing"): never a piece of it.
_RE_OTHER_TERMS: Final = re.compile(
    r"\b(?:commercial|licen[cs]ing|licen[cs]es)\b", re.IGNORECASE | re.ASCII
)
# Words of a part or a grant: never in a line of a holder's name inside a
# licence text.
_RE_PART_WORDS: Final = re.compile(
    r"\b(?:licen[cs]ed|under|includes?|portions?|derived|from|file)\b", re.ASCII
)
# Where a sentence before an "Alternatively" ends ("libfoo:" too), or a
# line: one with no stop ("Portions are derived from libfoo") is no part
# of the text after it.
_RE_SENTENCE: Final = re.compile(r"[.!?:;](?:\s|$)|\n")


def list_name(db: "LicenseDatabase", license_id: str) -> str:
    """The List name of *license_id* in *db*, or ``""``: what a statement
    may name a licence by (``choiceanswer.Held.name``)."""
    details = db.get_license_details(license_id)
    return details["name"] if details else ""


def _fills(words: str, search_text: str) -> bool:
    """Whether nothing in *words*, before an "Alternatively", is other than
    the licence text of *search_text* it goes with. The text runs from the
    first to the last sentence or line of four words or more with half its
    word 3-grams the text's; a line of a holder's name inside it ("IN NO
    EVENT SHALL BROADCOM CORPORATION BE LIABLE") is no judge. Before and
    after it, no sentence of four words or more ("MyApp is licensed under
    the Apache License 2.0.", "Foo Inc. maintains this driver.") and no
    words of other terms ("Commercial licenses:") that the text lacks."""
    padded = f" {search_text} "
    grams = set(gram_strings(search_text.split()))
    pieces = [normalize_text(piece).split() for piece in _RE_SENTENCE.split(words)]
    inside = [
        at
        for at, norm in enumerate(pieces)
        if len(norm) >= _SENTENCE_WORDS
        and 2 * sum(gram in grams for gram in gram_strings(norm)) >= len(norm) - 2
    ]
    for at, norm in enumerate(pieces):
        if inside and inside[0] <= at <= inside[-1]:
            # In the text a line of other words names its holder, never a
            # part or a grant ("This package includes code from libbar.").
            if (
                len(norm) >= _SENTENCE_WORDS
                and _RE_PART_WORDS.search(" ".join(norm))
                and grams.isdisjoint(gram_strings(norm))
            ):
                return False
            continue
        if len(norm) >= _SENTENCE_WORDS:
            return False
        if (
            _RE_OTHER_TERMS.search(" ".join(norm))
            and f" {' '.join(norm)} " not in padded
        ):
            return False  # "Commercial licenses:": terms of no text held
    return True


# The number of a heading, and the colon after it ("2. ISC License:").
_RE_NUMBERED: Final = re.compile(r"^(?:\(?[0-9a-zA-Z][.)]\s*)?(.*?)[:.]?$")


def _only_texts(db: "LicenseDatabase", text: str, ids: list[str]) -> bool:
    """Whether *text* (at most :data:`choicelines.FOREWORD_REACH` characters)
    is the texts of the licences *ids* and nothing else: each line runs
    inside one of them, names one of them ("2. ISC License:"), is a
    copyright line and no more, or holds no word (a rule, a number)."""
    if len(text) > FOREWORD_REACH:
        return False
    texts = [f" {db.get_search_text(lic_id)} " for lic_id in ids]
    for line in dict.fromkeys(MARKS.sub(" ", raw).strip() for raw in text.splitlines()):
        if re.search(r"[^\W\d_]", line) is None or copyright_line(line):
            continue
        norm = normalize_text(line)
        if any(f" {norm} " in each for each in texts):
            continue
        heading = _RE_NUMBERED.sub(r"\1", line)
        if _licence_named(db, heading) not in ids:
            return False
    return True


_RE_ARTICLE: Final = re.compile(r"^the\s+", re.IGNORECASE | re.ASCII)
_RE_PLURAL: Final = re.compile(r"(?<=\slicen[cs]e)s$", re.IGNORECASE | re.ASCII)


def _licence_named(db: "LicenseDatabase", name: str) -> str:
    """The one List licence, no GNU one, that *name* of an offer states
    whole, as ``resolve()`` reads it, or ``""``: a name of several licences
    ("the BSD license", "the MPL") states none. A list shares its article
    and its "licenses" ("the ISC and MIT licenses")."""
    bare = _RE_PLURAL.sub("", _RE_ARTICLE.sub("", name.strip(), count=1))
    for form in (name, bare):
        read = detect_read(db, form)
        found = read["expression"] if read else None
        if found and not is_gnu(found):
            # A row of the List: no "Apache-2.0+", no "... WITH ...".
            return found if db.get_license_details(found) else ""
    return ""


# IDs that are words of any README ("doc", "JSON"): their licences are told
# by the word "license" beside them.
_EVERYDAY: Final = frozenset({"doc", "json"})
# IDs that are names in ordinary code: a function of C, a library and its header.
_OF_CODE: Final = frozenset({"snprintf", "curl"})

# The family of an ID, by its short name: "EPL" of ``EPL-2.0``, "CC0".
_RE_FAMILY: Final = re.compile(r"^(?:[A-Z]{2,}L|CC0)(?=-)", re.ASCII)


def _listed(db: "LicenseDatabase") -> Callable[[str], bool]:
    """Whether a word is an ID of the List in any case ("isc"), or the short
    name of a family of them ("EPL" 2.0, "CC0"; not the "C" of ``C-UDA``):
    the ``Held.listed`` of *db*, its IDs read at the first word."""
    known: set[str] = set()

    def listed(word: str) -> bool:
        if not known:
            for row in db.get_all_names_and_ids():
                known.add(fold_case(row["license_id"]))
                known.update(_RE_FAMILY.findall(row["license_id"]))
            known.difference_update(_EVERYDAY)
        return word in known or fold_case(word) in known

    return listed


def held_round_alternative(
    db: "LicenseDatabase", text: str, variant: "Variant"
) -> list[str] | None:
    """The texts *text* holds whole once its "Alternatively" paragraph
    inside one is cut (``choicelines.without_alternative``): the text the
    alternative is offered to."""
    cut = without_alternative(text)
    if cut is None:
        return None
    return input_texts(db, text_candidates(db, cut), variant)


def short_choice(
    db: "LicenseDatabase",
    flags: Callable[[str], "LicenseFlags"],
    ctx: "MatchContext",
) -> "list[RawMatch | InternalMatch] | None":
    """:func:`choice_result` of an input too short to hold a licence text
    ("Dual-licensed under the MIT and ISC licenses."), before the name tier
    answers one half of it; None for a longer one
    or for one that states no choice."""
    if ctx.word_count >= SHORT_TEXT_WORDS:
        return None
    return choice_result(db, flags, ctx, lambda variant: None)


def _spelt(db: "LicenseDatabase") -> Callable[[str], bool]:
    """Whether a word is an ID of the List as the List writes it, for the words
    of code, where "zlib" and "loop" are no licences (``Zlib``, ``LOOP``), nor is a
    call of "snprintf"."""
    known: set[str] = set()

    def spelt(word: str) -> bool:
        if not known:
            known.update(row["license_id"] for row in db.get_all_names_and_ids())
        return word in known and fold_case(word) not in _EVERYDAY | _OF_CODE

    return spelt


def _stated(
    db: "LicenseDatabase", text: str, names: Held, variant: "Variant"
) -> Choice | None:
    """The choice *text* states, its links and Rust's list read as prose
    (``choicelinks.plain_choice``), or read in the comment a source file opens
    with (:func:`_in_a_header`). The first only adds an answer: where it gives
    none, the text as written decides. A header may take one away too."""
    plain = plain_choice(text)
    if plain != text:
        choice = choice_of(plain, names, variant)
        if choice is not None and choice.expression:
            choice.evidence["value"] = text
            return choice
    choice = choice_of(text, names, variant)
    if choice is not None and choice.expression:
        return choice
    return _in_a_header(db, text, names, variant) or choice


def _in_a_header(
    db: "LicenseDatabase", text: str, names: Held, variant: "Variant"
) -> Choice | None:
    """The choice stated in the comment *text* opens with, only where the rest of
    *text* says nothing of a licence or of terms, as a bundle of files does, or a
    sentence that ends the choice. ``Choice("")`` for one in doubt, whatever
    comes after it: to the readers of prose code is the next entry of a list, and
    a tier would answer half of the choice. None where it states none."""
    found = header_of(text)
    if found is None:
        line = first_line_of(text)
        choice = choice_of(line, names, variant) if line else None
        return None if choice is None or choice.expression else choice
    header, end = found
    choice = choice_of(header, names, variant)
    if choice is None or not choice.expression:
        return choice
    # Read only now: few files state a choice, and any of them may be long.
    rest = words_after(text, end)
    if states_terms(rest) or both_apply(rest) or tells_of_a_licence(rest, _spelt(db)):
        return None
    choice.evidence["value"] = text
    return choice


def _held(db: "LicenseDatabase", ids: Callable[[], list[str] | None]) -> Held:
    """What a choice asks of the texts *ids* of an input, answered by *db*."""

    def quoted(statement: str, held: list[str]) -> bool:
        # A statement of a held text ("Alternatively" in the MPL's Exhibit A)
        norm = normalize_text(statement)
        return any(norm in db.get_search_text(lic_id) for lic_id in held)

    def near(window: str, lic_id: str) -> bool:
        # A text the statement leaves unnamed sits right beside it.
        return shares_words(normalize_text(window), db.get_search_text(lic_id))

    return Held(
        ids,
        quoted,
        lambda lic_id: list_name(db, lic_id),
        near,
        lambda words, lic_id: _fills(words, db.get_search_text(lic_id)),
        lambda text, lic_ids: _only_texts(db, text, lic_ids),
        lambda name: _licence_named(db, name),
        _listed(db),
    )


def choice_result(
    db: "LicenseDatabase",
    flags: Callable[[str], "LicenseFlags"],
    ctx: "MatchContext",
    held: Callable[["Variant"], list[str] | None],
) -> "list[RawMatch | InternalMatch] | None":
    """The result of the choice of licences ``ctx.target_text`` states: its
    two parties as one expression with the texts the input holds (*held*
    under the ``variant`` option, asked only where it states a choice),
    ``[]`` for half a choice (also where ``exclude``, ``only_spdx`` or
    ``only_common`` takes a party out), None where it states none or the
    tiers' answer stands. *flags* gives the SPDX, OSI and FSF flags of the
    expression."""
    # What the search of whole texts found, run once for the readings of the text.
    found: list[list[str] | None] = []
    variant = ctx.request.get("variant", DEFAULT)

    def texts_held() -> list[str] | None:
        if not found:
            found.append(held(variant))
        return found[0]

    choice = _stated(db, ctx.target_text, _held(db, texts_held), variant)
    if choice is None:
        return None
    read = choice.expression and detect_read(db, choice.expression)
    expression = read["expression"] if read else None
    if expression is None or input_exceptions(db, ctx.target_text):
        return []  # an exception text held: the choice may be of it too
    rows, filters = list_flags(db), filters_of(ctx.request)
    if not all(passes(i, rows.get(i), filters) for i in expression.split(" OR ")):
        return []  # a filter takes a party out: the rest is half a choice
    match = match_of(expression, flags(expression))
    match["method"] = "text"
    match["exact"] = False
    match["score"] = choice.score
    match["evidence"] = choice.evidence
    if found and found[0]:
        match["texts"] = list(found[0])
    if choice.guessed:
        warn_guess(grant_stem(choice.guessed), choice.guessed)
    return [match]
