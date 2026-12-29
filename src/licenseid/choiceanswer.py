# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The answer of an input that states a choice of licences (roadmap item 91).

The decision on the evidence: ``licenseid.choicenotice`` says the input states
a choice, ``licenseid.choiceoffer`` which licences it offers, read by fixed
shapes only ("dual licensed under MIT or ISC"; a sentence in none of them is
one not read). The parties are the licences the input holds whole (its
``TEXTS``, or those it holds once an inner "Alternatively" paragraph is cut:
``choicematch.held_round_alternative``) and, where it holds no GNU text, the
GNU licences the offer grants (``gplheaders.licence_grants``), and a licence
it only names, where the whole name is one licence (``Held.read``: "the Apache
License, Version 2.0", never "the BSD license"). Every text held must be one
the offer names (``licenseid.choicenames``: a whole word of its ID or its List
name, of its version where one is stated), or one the offer ends by pointing
at ("the following license:", two for "the following licenses:"); else the
statement is of a part (a third-party notice) and gives no opinion, as where a
GNU text held is of another version than the offer grants. Each name of the
offer holds only its slot words (``choicenames.SLOT_WORDS``: "the", "license",
"version"), a qualifier of a BSD name ("new BSD") or the version of a licence
offered. Two parties, every sentence read and nothing else in a name: the
choice of both, ``A OR B`` (the order ``resolve()`` writes it). One party, a
sentence not read, a word no slot holds ("the EPL", "version 2 or 3", "unless
..."), or an "Alternatively" whose first licence was never read: none, as half
of a choice is no answer (roadmap item 88), and so where it lists several
names of which none is read. No statement, or one that lists no licence: no
opinion, the tiers' answer stands.

The variant of a GNU party is read as a text match reads it
(``licenseid.variants``), from the offer alone (the GPL's own "How to
Apply" grants later versions): ``-or-later`` where the offer grants later
versions, ``-only`` where it states "only", else the ``variant`` option's
form, ``-only`` under ``auto`` (a guess, said once). A licence that is no
GNU one is its text's ID as ``TEXTS`` names it.
"""

import bisect
import re
from collections.abc import Callable
from typing import Final, NamedTuple

from licenseid.choiceended import ended
from licenseid.choicelines import foreword, goes_on_below
from licenseid.choicenames import (
    Named,
    gnu_family,
    gnu_names,
    gnu_stems,
    is_gnu,
    leftover,
    named_spans,
    same_versions,
    spaced,
    version_of,
)
from licenseid.choicenotice import (
    both_apply,
    choice_statements,
    doubtful_statements,
    of_one_entry,
)
from licenseid.choiceoffer import NOT_READ, UNREAD, offer_of
from licenseid.gplheaders import licence_grants
from licenseid.listlookup import fold_case
from licenseid.plusoperator import grant_stem
from licenseid.ranking import only_signal, or_later_signal
from licenseid.types import Evidence, Variant
from licenseid.variants import notice_id

__all__ = [
    "CHOICE_SCORE",
    "STATED_SCORE",
    "WINDOW",
    "Choice",
    "Held",
    "choice_of",
    "shares_words",
]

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


# A "+" after a version in words ("the GPL v2+", "version 2+", "License
# 2.0+") or a comparison before one ("GPL (>= 2)", "GPL \u2265 2"): a grant
# of later versions no reader of the offer reads (the ID "GPL-2.0+" is read).
_RE_VERSION_MARK: Final = re.compile(
    r"\b(?:v|version |licen[cs]e,? )\d+(?:\.\d+)*\s?\+|[<>\u2264\u2265]=?\s*v?\d",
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
    MPL's Exhibit A), the List *name* of an ID, and whether a window of
    words is a piece of a licence's text (*near*, :func:`shares_words`)."""

    ids: Callable[[], list[str] | None]
    quoted: Callable[[str, list[str]], bool]
    name: Callable[[str], str]
    near: Callable[[str, str], bool] = lambda window, license_id: False
    #: Whether a licence's text fills the words before an "Alternatively"
    #: (:func:`choicelines.foreword`): nothing there but that text.
    fills: Callable[[str, str], bool] = lambda words, license_id: True
    #: Whether the text after "the following licenses:" is the texts of
    #: those licences and nothing else.
    follow: Callable[[str, list[str]], bool] = lambda text, licences: False
    #: The one licence, no GNU one, a name states whole ("the Apache License,
    #: Version 2.0"), or empty ("the BSD license", "the MPL").
    read: Callable[[str], str] = lambda name: ""
    #: Whether a word is an ID of the List, or a family's name ("EPL").
    listed: Callable[[str], bool] = lambda word: False


class _Offered(NamedTuple):
    """What a statement offers: the texts held, the clauses that offer the
    choice, and the words right before an "Alternatively" and right after
    each statement (:data:`WINDOW`), where a text it leaves unnamed sits;
    the words before each "Alternatively" (:func:`choicelines.foreword`),
    which that text must fill; and the text after each statement, which
    the texts of "the following licenses:" must fill."""

    texts: list[str]
    clauses: list[str]
    before: list[str]
    after: list[str]
    forewords: list[str]
    tails: list[str]
    cut: bool  # a statement goes on past the blank line it is cut at
    entry: bool  # it may be of one entry of a list of works
    ended: bool  # another sentence ends the choice


#: How many words round a statement a text it leaves unnamed is looked for
#: in: the end of the text an "Alternatively" is an alternative to, or the
#: start of the one a pointing ("the following license:") points at.
WINDOW: Final = 40
# How many characters are read for the words of a window.
_REACH_WORDS: Final = WINDOW * 30


def shares_words(window: str, search_text: str) -> bool:
    """Whether most word 3-grams of *window* (normalised words, at least
    :data:`_LEAST_GRAMS` of them) are in *search_text*: the window is a
    piece of that licence's text, a heading or copyright line round it
    aside."""
    words = window.split()
    grams = set(zip(words, words[1:], words[2:]))
    if len(grams) < _LEAST_GRAMS:
        return False
    padded = f" {search_text} "
    found = sum(f" {' '.join(gram)} " in padded for gram in grams)
    return 2 * found > len(grams)


_LEAST_GRAMS: Final = 8


def _parties(offer: str, held: list[str]) -> dict[str, str]:
    """The licences of the choice, by folded stem: each text the input holds
    whole, and where none is a GNU text, each GNU licence the *offer* grants
    (``GNU:<stem>`` marks a GNU party, its form decided by
    :func:`_gnu_form`)."""
    parties: dict[str, str] = {}
    for licence in held:
        if is_gnu(licence):
            parties[fold_case(grant_stem(licence))] = "GNU:" + grant_stem(licence)
        else:
            parties[fold_case(licence)] = licence
    if not any(value.startswith("GNU:") for value in parties.values()):
        for grant in licence_grants(offer):
            stem = grant_stem(grant.license_id)
            parties[fold_case(stem)] = "GNU:" + stem
        if len(stems := gnu_stems(offer)) == 1:  # "the MIT or GPL Version 2"
            parties[fold_case(stems[0])] = "GNU:" + stems[0]
    return parties


def _named(clauses: list[str], texts: list[str], held: Held) -> dict[str, str]:
    """The licences the *clauses* name in full and the input holds no text
    of, by the name: each name read whole (``Held.read``) that names no text
    held."""
    found: dict[str, str] = {}
    for name in " | ".join(clauses).split(" | "):
        if any(named_spans(lic, held.name(lic), name) for lic in texts):
            continue
        licence = held.read(name)
        if licence:
            found[name] = licence
    return found


def _gnu_form(
    stem: str, offer: str, text: str, variant: Variant
) -> tuple[str, Evidence, bool]:
    """The ID of the GNU licence *stem* in the choice, the evidence of its
    form, and whether that form is a guess: read from the *offer* alone
    (with its "; either version 2 ..., or any later version"), never from
    what it leaves out ("..., except the parser, which is under the GPL
    version 2 or any later version") or the texts held (the GPL's "How to
    Apply" grants later versions)."""
    only_id, later_id = stem + "-only", stem + "-or-later"
    later = or_later_signal(offer, False)(only_id)
    only = not later and only_signal(offer, False)(only_id)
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


def _unread(texts: list[str], held: Held, offer: str, gnu: list[str]) -> bool:
    """Whether the *offer* says more than its parties: a GNU name of another
    family or version than the GNU party (*gnu*), or a word no name of a
    party holds and no slot word (``choicenames.SLOT_WORDS``): another
    licence, or a condition ("MPL 2.0", "Boost", "proprietary", "version 2
    or 3")."""
    spans = [
        Named(start, end, version_of(lic) or "", owner=_owner(lic))
        for lic in texts
        for start, end in named_spans(lic, held.name(lic), offer)
    ]
    ours = {(gnu_family(p), version_of(p)) for p in (g.split(":", 1)[1] for g in gnu)}
    names = gnu_names(offer)
    for _, _, family, version in names:
        if not any(f == family and same_versions(version, v) for f, v in ours):
            return True
    party = {f: v for f, v in ours if v}  # "the GPL as published ..., version 2"
    spans += [
        Named(s, e, v or party.get(f, ""), True, f"GNU:{f}") for s, e, f, v in names
    ]
    return _two_in_a_name(offer, spans) or bool(leftover(offer, spans))


def _owner(license_id: str) -> str:
    """The licence a name of *license_id* names: a GNU one by its family."""
    return f"GNU:{gnu_family(license_id)}" if is_gnu(license_id) else license_id


def _two_in_a_name(offer: str, spans: list[Named]) -> bool:
    """Whether a name of the *offer* (between two "|") names two licences
    ("the MIT license of the ISC license")."""
    bars = [at for at, char in enumerate(offer) if char == "|"]
    owners: dict[int, set[str]] = {}
    for span in spans:
        owners.setdefault(bisect.bisect(bars, span.start), set()).add(span.owner)
    return any(len(each) > 1 for each in owners.values())


def _offered(text: str, held: Held) -> _Offered | None:
    """The texts *text* holds whole and the clauses that offer the choice
    it states, each its marks one space; None where it states none, or
    each statement is quoted from a held text."""
    statements = choice_statements(text)
    if not statements:
        return None
    texts = held.ids() or []
    # Quoted from a held text by its own sentences, not a sentence of terms
    # after them (the MPL's Exhibit A, then its "If you wish to allow ...").
    cores = choice_statements(text, terms=False)
    statements = [
        line for line, core in zip(statements, cores) if not held.quoted(core, texts)
    ]
    offers = [offer_of(line) for line in statements]
    clauses = [spaced(clause) for offer in offers for clause in offer]
    if not clauses:
        return None
    before, after, forewords, tails = [], [], [], []
    cut = False
    for line, offer in zip(statements, offers):
        at = text.find(line)
        head = text[max(0, at - _REACH_WORDS) : at].split()
        unread = [clause for clause in offer if clause.startswith(UNREAD)]
        before += [
            " ".join((head + clause[len(UNREAD) :].split())[-WINDOW:])
            for clause in unread
        ]
        # The sentence before the "Alternatively" too: the end of its text.
        forewords += [
            "\n".join([foreword(text, at), clause[len(UNREAD) :]]) for clause in unread
        ]
        end = at + len(line)
        after.append(" ".join(text[end : end + _REACH_WORDS].split()[:WINDOW]))
        tails.append(text[end:])
        cut = cut or goes_on_below(text, at, end)
    return _Offered(
        texts,
        clauses,
        before,
        after,
        forewords,
        tails,
        cut,
        entry=of_one_entry(text, statements, held.listed),
        ended=ended(text, statements, held.listed),
    )


# Words of a grant in the sentence before an "Alternatively" that grants no
# licence of the whole work ("Parts are under MIT", "is not licensed
# under", "subject to"): it grants something, so no text held is taken for
# the licence the "Alternatively" is an alternative to.
_RE_GRANT_WORDS: Final = re.compile(
    r"\b(?:licen[cs]\w*|under|terms|subject[ ]to|covered[ ]by)\b",
    re.IGNORECASE | re.ASCII,
)


def _unread_before(clauses: list[str]) -> tuple[bool, bool]:
    """Whether the *clauses* offer a licence never read beside an
    "Alternatively" (:data:`UNREAD`), and whether a sentence before one
    holds words of a grant (:data:`_RE_GRANT_WORDS`)."""
    marks = [clause[len(UNREAD) :] for clause in clauses if clause.startswith(UNREAD)]
    return bool(marks), any(_RE_GRANT_WORDS.search(words) for words in marks)


def choice_of(text: str, held: Held, variant: Variant) -> Choice | None:
    """The answer to the choice *text* states, from the clauses that offer
    it (``choiceoffer.offer_of``): its parties the texts it holds whole
    (*held*, asked only where it states one: ``TEXTS``), each one the
    offer names or points at (an "Alternatively" with no licence named
    before it points at one), its GNU grants, and the licences it names
    whole. None where *text* states no choice, or lists no licence; none
    (``Choice("")``) where any of it is in doubt: half a choice, a text held
    it leaves out, a third licence, a sentence not read. A statement quoted
    from a held text (``Held.quoted``) states no choice of the input."""
    offered = _offered(text, held)
    if offered is None or offered.ended or both_apply(text):
        # No statement read, one that has ended, or "You must comply with both
        # licenses."
        return _doubtful(text, held) if offered is None else Choice("", Evidence())
    texts, clauses = offered.texts, offered.clauses
    # An "Alternatively" whose first licence is never read offers its own
    # beside a text held (the BSD text before it) as a pointing does; not
    # where the sentence before grants something itself.
    unread, granting = _unread_before(clauses)
    clauses = [clause for clause in clauses if not clause.startswith(UNREAD)]
    # A sentence in no shape read names texts, but offers none for sure.
    not_read = any(clause.startswith(NOT_READ) for clause in clauses)
    clauses = [clause.removeprefix(NOT_READ) for clause in clauses]
    offer = " | ".join(clauses)
    unnamed = [lic for lic in texts if not named_spans(lic, held.name(lic), offer)]
    # A text left unnamed sits where the statement points: right after a
    # pointing, or right before an "Alternatively" (its last sentences).
    placed = _placed(unnamed, offered, held, _pointed(clauses))
    # Of one entry of a list, maybe: a licence only named is no party.
    named = {} if offered.entry else _named(clauses, texts, held)
    parties = list(
        (_parties(offer, texts) | {fold_case(i): i for i in named.values()}).values()
    )
    if not parties:
        # None read: a licence the statement offers unread (random.c's
        # "ALTERNATIVELY, ... the GNU General Public License"), or two it
        # names, make the one the tiers may find a half.
        half = unread or not_read or (" | " in offer and not offered.entry)
        return Choice("", Evidence()) if half else None
    gnu = [party for party in parties if party.startswith("GNU:")]
    doubts = (
        bool(unnamed) and granting,  # "Parts are under ... Alternatively, ..."
        len(unnamed) > _pointed(clauses) + unread,  # a text it leaves out
        len(parties) != 2,  # half a choice, or a third licence
        len(gnu) > 1,  # one evidence states one GNU form
        not_read or offered.cut,
        bool(unread) and not unnamed,
        not placed,  # a text elsewhere in the input: of a part
        _RE_VERSION_MARK.search(offer) is not None,  # "GPL v2+": a form unread
        # More before an "Alternatively" than the text it is an alternative
        # to ("This product includes code from libfoo:"): a part's.
        not all(held.fills(w, lic) for w in offered.forewords for lic in unnamed),
    )
    # The names read whole hold no word left to judge.
    rest = " | ".join(n for n in offer.split(" | ") if n not in named)
    if any(doubts) or _unread(texts, held, rest, gnu):
        # The statement is the work's: any doubt is no answer, never the
        # tiers' answer of one licence (half a choice).
        return Choice("", Evidence())
    return _both(parties, offer, text, variant)


def _placed(unnamed: list[str], offered: _Offered, held: Held, pointed: int) -> bool:
    """Whether each text left *unnamed* sits where a statement points: beside
    it, or both of *pointed* two ("the following licenses:") after it with
    nothing else, the second past :data:`WINDOW`."""
    windows = offered.before + offered.after
    if all(any(held.near(w, lic) for w in windows) for lic in unnamed):
        return True
    return len(unnamed) == pointed == 2 and any(
        held.follow(tail, unnamed) for tail in offered.tails
    )


def _doubtful(text: str, held: Held) -> Choice | None:
    """No answer (``Choice("")``) where a statement whose subject no reader
    can judge ("Dulwich may be used under either of two licenses")
    names a text held: that text alone would be half a choice. Else
    None."""
    statements = doubtful_statements(text)
    if not statements:
        return None
    texts = held.ids() or []
    offer = spaced(" | ".join(statements))
    if any(named_spans(lic, held.name(lic), offer) for lic in texts):
        return Choice("", Evidence())
    return None


def _both(parties: list[str], offer: str, text: str, variant: Variant) -> Choice:
    """The choice of the two *parties*, the form of a GNU one read from
    the *offer* (:func:`_gnu_form`)."""
    operands: list[str] = []
    evidence = Evidence(value=text)
    guessed = ""
    for party in parties:
        if party.startswith("GNU:"):
            lic_id, evidence, guess = _gnu_form(party[4:], offer, text, variant)
            guessed = lic_id if guess else guessed
            operands.append(lic_id)
        else:
            operands.append(party)
    return Choice(" OR ".join(operands), evidence, guessed)
