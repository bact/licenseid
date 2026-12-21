# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The answer of an input that states a choice of licences (roadmap item 91).

The decision on the evidence: ``licenseid.choicenotice`` says the input
states a choice; the parties are the licences the input holds whole (its
``TEXTS``) and, where it holds no GNU text, the GNU licences its statements
of the choice grant (``gplheaders.licence_grants``). Every text held must
be one the statements name, by a word of its ID ("MIT", "BSD", "CC0",
"OpenIB") or by its List name up to its version ("Mozilla Public License",
"GNU Lesser General Public License"), or the one text a statement ends by
pointing at ("subject to the following license:"); else the statement is
of a part (a third-party notice) and gives no opinion. Two parties: the choice of both,
``A OR B`` (the order ``resolve()`` writes it). One party: none, as half of
a choice is no answer (roadmap item 88). None or more than two: no opinion,
the tiers' answer stands (a file of several texts already has none).

The variant of a GNU party is read as a text match reads it
(``licenseid.variants``): ``-or-later`` where the input grants later
versions, ``-only`` where it states "only", else the ``variant`` option's
form, ``-only`` under ``auto`` (a guess, said once). A licence that is no
GNU one is its text's ID as ``TEXTS`` names it.
"""

import re
from collections.abc import Callable
from typing import Final, NamedTuple

from licenseid.choicenotice import choice_statements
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

# The words of a licence ID that name it in prose ("BSD" of BSD-3-Clause,
# "CC0", "OpenIB" of Linux-OpenIB): three characters or more from a letter,
# not a word of a form.
_RE_ID_WORD: Final = re.compile(r"[A-Za-z][A-Za-z0-9]{2,}", re.ASCII)
_FORM_WORDS: Final = frozenset(
    {"clause", "only", "later", "linux", "with", "exception"}
)

# A List name up to its version ("Mozilla Public License" of "Mozilla
# Public License 2.0", "GNU Lesser General Public License" of "... v2.1
# only").
_RE_VERSION: Final = re.compile(
    r"\s+(?:v(?:ersion)?\s*)?\d.*", re.IGNORECASE | re.ASCII
)

# A statement that ends by pointing at the text after it ("subject to the
# following license:", "the BSD license below:"): it names that one text.
_RE_POINTS_ON: Final = re.compile(
    r"\b(?:the following licen[cs]e|licen[cs]e below)[\s*#/]*:?[\s*#/]*$",
    re.IGNORECASE | re.ASCII,
)

# Comment marks and white space, one space in a name.
_RE_SPACES: Final = re.compile(r"[\s*#/]+")

# A GNU licence ID: GPL, LGPL or AGPL with a version.
_RE_GNU: Final = re.compile(r"(?:A|L)?GPL-\d", re.IGNORECASE | re.ASCII)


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


def _named(license_id: str, name: str, statements: str) -> bool:
    """Whether *statements* name the licence *license_id*: a whole word of
    its ID (:data:`_RE_ID_WORD`; "GPLv3" names GPL), or its List *name*
    up to its version."""
    words = {w.lower() for w in _RE_ID_WORD.findall(license_id)} - _FORM_WORDS
    flags = re.IGNORECASE | re.ASCII
    if any(
        re.search(rf"\b{word}(?:v?\d|(?![A-Za-z0-9]))", statements, flags)
        for word in words
    ):
        return True
    head = _RE_VERSION.sub("", name).strip().lower()
    return " " in head and head in _RE_SPACES.sub(" ", statements).lower()


def _parties(statements: str, held: list[str]) -> dict[str, str]:
    """The licences of the choice, by folded stem: each text the input holds
    whole, and where none is a GNU text, each GNU licence the *statements*
    grant (``GNU:<stem>`` marks a GNU party, its form decided later)."""
    parties: dict[str, str] = {}
    for licence in held:
        if _RE_GNU.match(licence):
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


def choice_of(text: str, held: Held, is_pure: bool, variant: Variant) -> Choice | None:
    """The answer to the choice *text* states, its parties the texts it
    holds whole (*held*, asked only where it states one: ``TEXTS``), each one
    the statements name, and its GNU grants; None where *text* states no
    choice, a text held is not named, or the parties are none or more than
    two. A statement quoted from a held text (``Held.quoted``) states no
    choice of the input."""
    statements = choice_statements(text)
    if not statements:
        return None
    texts = held.ids() or []
    statements = [line for line in statements if not held.quoted(line, texts)]
    if not statements:
        return None
    joined = "\n\n".join(statements)
    unnamed = [lic for lic in texts if not _named(lic, held.name(lic), joined)]
    pointed = any(_RE_POINTS_ON.search(line) for line in statements)
    if len(unnamed) > (1 if pointed else 0):
        return None  # a text of something else: a notice of a part
    parties = list(_parties(joined, texts).values())
    if len(parties) == 1:
        return Choice("", Evidence())
    gnu = [party for party in parties if party.startswith(("GNU:", "GNU+:"))]
    if len(parties) != 2 or len(gnu) > 1:  # one evidence states one GNU form
        return None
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
