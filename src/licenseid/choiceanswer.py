# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The answer of an input that states a choice of licences (roadmap item 91).

The decision on the evidence: ``licenseid.choicenotice`` says the input
states a choice and which clauses offer it (``offer_of``: "dual licensed
under MIT or the GPL", not ", and it links against zlib"). The parties are
the licences the input holds whole (its ``TEXTS``) and, where it holds no
GNU text, the GNU licences the offer grants (``gplheaders.licence_grants``).
Every text held must be one the offer names (``licenseid.choicenames``:
a whole word of its ID or its List name, of its version where one is
stated), or one the offer ends by pointing at ("the following license:",
two for "the following licenses:"); else the statement is of a part (a
third-party notice) and gives no opinion, as where a GNU text held is of
another version than the offer grants. Two parties and no other licence
mentioned: the choice of both, ``A OR B`` (the order ``resolve()`` writes
it). One party, or a licence offered that no text held accounts for: none,
as half of a choice is no answer (roadmap item 88). None, or more than two
licences offered: no opinion, the tiers' answer stands.

The variant of a GNU party is read as a text match reads it
(``licenseid.variants``): ``-or-later`` where the input grants later
versions, ``-only`` where it states "only", else the ``variant`` option's
form, ``-only`` under ``auto`` (a guess, said once). A licence that is no
GNU one is its text's ID as ``TEXTS`` names it.
"""

import re
from collections.abc import Callable
from typing import Final, NamedTuple

from licenseid.choicenames import is_gnu, mentions, named_spans, spaced
from licenseid.choicenotice import choice_statements, offer_of
from licenseid.gplheaders import licence_grants
from licenseid.listlookup import fold_case
from licenseid.plusoperator import grant_stem
from licenseid.ranking import only_signal, or_later_signal
from licenseid.types import Evidence, Variant
from licenseid.variants import notice_id

__all__ = ["CHOICE_SCORE", "STATED_SCORE", "Choice", "Held", "choice_of"]

#: The score of a choice whose GNU form is a guess or the option's: that of
#: a GNU notice whose grant sentence states its version
#: (``markers._header_score``); a choice whose forms are all stated has
#: :data:`STATED_SCORE`, that of an "or later" grant.
CHOICE_SCORE: Final = 0.90
STATED_SCORE: Final = 0.92

# A clause that ends by pointing at the text after it ("subject to the
# following license:", "either of the following licenses:", "the BSD
# license below:"): it offers that text, or the two after it.
_RE_POINTS_ON: Final = re.compile(
    r"\b(?:the following licen[cs]e(s?)|licen[cs]e(s?) below) ?(?::)? ?$",
    re.IGNORECASE | re.ASCII,
)


class Choice(NamedTuple):
    """The answer to a stated choice: *expression* (empty for none: half a
    choice), the *evidence* of its GNU form, and the GNU ID whose form is a
    guess (*guessed*, empty for none), for the warning."""

    expression: str
    evidence: Evidence
    guessed: str = ""

    @property
    def score(self) -> float:
        """:data:`STATED_SCORE` when no form is a guess, else
        :data:`CHOICE_SCORE`."""
        return CHOICE_SCORE if self.guessed else STATED_SCORE


class Held(NamedTuple):
    """What a choice asks of the texts an input holds whole: their IDs
    (*ids*, asked only where it states a choice: ``TEXTS``), whether a
    statement is *quoted* from one of them (the "Alternatively" of the
    MPL's Exhibit A), and the List *name* of an ID."""

    ids: Callable[[], list[str] | None]
    quoted: Callable[[str, list[str]], bool]
    name: Callable[[str], str]


def _parties(statements: str, held: list[str]) -> dict[str, str]:
    """The licences of the choice, by folded stem: each text the input holds
    whole, and where none is a GNU text, each GNU licence the *statements*
    grant (``GNU:<stem>`` marks a GNU party, its form decided later)."""
    parties: dict[str, str] = {}
    for licence in held:
        if is_gnu(licence):
            parties[fold_case(grant_stem(licence))] = "GNU:" + grant_stem(licence)
        else:
            parties[fold_case(licence)] = licence
    if not any(value.startswith("GNU:") for value in parties.values()):
        for grant in licence_grants(statements):
            stem = grant_stem(grant.license_id)
            if grant.or_later:  # the window of the grant says so
                parties[fold_case(stem)] = "GNU+:" + stem
            else:
                parties.setdefault(fold_case(stem), "GNU:" + stem)
    return parties


def _gnu_form(
    stem: str, granted: bool, text: str, is_pure: bool, variant: Variant
) -> tuple[str, Evidence, bool]:
    """The ID of the GNU licence *stem* in the choice, the evidence of its
    form, and whether that form is a guess."""
    only_id, later_id = stem + "-only", stem + "-or-later"
    later = granted or or_later_signal(text, is_pure)(only_id)
    only = not later and only_signal(text, is_pure)(only_id)
    evidence = Evidence(value=text, later=later, only=only)
    if later:
        return later_id, evidence, False
    if only:
        return only_id, evidence, False
    if variant == "or-later":
        return later_id, evidence, True
    return notice_id(only_id, text), evidence, True


def _pointed(clauses: list[str]) -> int:
    """How many texts the *clauses* point at: two for "the following
    licenses:", one for "the following license:"."""
    counts = [
        2 if any(m.groups()) else 1
        for m in (_RE_POINTS_ON.search(clause) for clause in clauses)
        if m
    ]
    return max(counts, default=0)


def _conflicts(texts: list[str], offer: str) -> bool:
    """Whether the *offer* grants a GNU licence of the family of a held GNU
    text but never its version ("GPL Version 2" beside a GPL-3.0 text)."""
    grants = licence_grants(offer)
    for licence in filter(is_gnu, texts):
        stem = fold_case(grant_stem(licence))
        family = stem.split("-", 1)[0]
        stems = {
            fold_case(grant_stem(g.license_id))
            for g in grants
            if g.family.lower() == family
        }
        if stems and stem not in stems:
            return True
    return False


def _others(texts: list[str], held: Held, offer: str, gnu: bool) -> int:
    """How many licences the *offer* mentions that no held text accounts
    for, by a name it overlaps, of :func:`licenseid.choicenames.mentions`;
    a GNU one only where no GNU
    licence is a party (*gnu*); one per first word ("Apache License",
    "Apache-2.0")."""
    claimed = [
        span for lic in texts for span in named_spans(lic, held.name(lic), offer)
    ]
    others = {
        offer[start:end].split()[0].split("-")[0].lower()
        for start, end, of_gnu in mentions(offer)
        if not (of_gnu and gnu) and not any(s < end and start < e for s, e in claimed)
    }
    return len(others)


def _offered(text: str, held: Held) -> tuple[list[str], list[str]] | None:
    """The texts *text* holds whole and the clauses that offer the choice
    it states, each its marks one space; None where it states none, or
    each statement is quoted from a held text."""
    statements = choice_statements(text)
    if not statements:
        return None
    texts = held.ids() or []
    statements = [line for line in statements if not held.quoted(line, texts)]
    clauses = [spaced(c) for line in statements for c in offer_of(line)]
    return (texts, clauses) if clauses else None


def choice_of(text: str, held: Held, is_pure: bool, variant: Variant) -> Choice | None:
    """The answer to the choice *text* states, from the clauses that offer
    it (``choicenotice.offer_of``): its parties the texts it holds whole
    (*held*, asked only where it states one: ``TEXTS``), each one the
    offer names or points at, and its GNU grants. None where *text* states
    no choice, a text held is not offered, or more than two licences are;
    none (``Choice("")``, half a choice) where the offer names a licence
    the input does not hold. A statement quoted from a held text
    (``Held.quoted``) states no choice of the input."""
    offered = _offered(text, held)
    if offered is None:
        return None
    texts, clauses = offered
    offer = " | ".join(clauses)
    unnamed = [lic for lic in texts if not named_spans(lic, held.name(lic), offer)]
    if len(unnamed) > _pointed(clauses) or _conflicts(texts, offer):
        return None  # a text of something else: a notice of a part
    parties = list(_parties(offer, texts).values())
    gnu = [party for party in parties if party.startswith(("GNU:", "GNU+:"))]
    others = _others(texts, held, offer, bool(gnu))
    # One evidence states one GNU form: two GNU parties give no opinion.
    if not parties or len(parties) + others > 2 or len(gnu) > 1:
        return None
    if len(parties) == 1:  # with a licence no text held accounts for too
        return Choice("", Evidence())
    operands: list[str] = []
    evidence = Evidence(value=text)
    guessed = ""
    for party in parties:
        if party in gnu:
            stem = party.split(":", 1)[1]
            lic_id, evidence, guess = _gnu_form(
                stem, party.startswith("GNU+:"), text, is_pure, variant
            )
            guessed = lic_id if guess else guessed
            operands.append(lic_id)
        else:
            operands.append(party)
    return Choice(" OR ".join(operands), evidence, guessed)
