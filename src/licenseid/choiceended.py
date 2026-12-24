# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Whether an input that states a choice of licences also ends it: "This
project is dual-licensed under the MIT License and the Apache License. ...
As of version 2.0, foo is licensed under the GPL-3.0-only." Such a choice is
of an older version, so it is no answer.

Three kinds of sentence end it:

- one that denies the choice, or a licence it offers ("is no longer
  dual-licensed", "This no longer applies", "is no longer under the MIT
  License");
- one that grants the work a licence the choice does not offer from a version
  or a date on, or now ("As of version 2.0, foo is licensed under the
  GPL-3.0-only", "was relicensed under the ISC License");
- one after the choice that grants "this project" such a licence.

The subject and the licence are both asked: a part's grant ("The bundled font
is now under the OFL"), an end of another licence ("no longer under the GPL")
and a licence text's own words ("You may no longer exercise any of the rights
granted to You by this License") end nothing.
"""

import re
from collections.abc import Callable, Iterator
from typing import Final

from licenseid.choicelines import MARKS, SENTENCE_END
from licenseid.choicenotice import grants_the_work

__all__ = ["ended"]

_FLAGS: Final = re.IGNORECASE | re.ASCII

# The work as a subject: "it", "we", "this project", "the code", or one name
# ("foo"). Not "the documentation", nor a plural ("contributions are").
_WORK: Final = (
    r"(?:it|we|(?:this|the)\s+(?:(?:whole|entire|source)\s+)?(?:software|program"
    r"|project|package|work|library|code|tool|application|repository|crate|module)"
    r"|(?!(?:documentation|this|that|you|which|and|or)\b)[\w.-]+(?![\w.-]|\s+are\b))"
)
# From a version or a date on. Those of the first row name the versions
# themselves; "GPL version 2 or later" is why they stand before a grant only.
_VERSIONS: Final = (
    r"(?:(?:all\s+)?(?:the\s+)?(?:newer|later|current|latest|future)"
    r"\s+(?:versions?|releases?)"
    r"|versions?\s+v?\d[\w.]*\s+(?:and|or)\s+(?:later|newer|above|up|onwards?)"
    r"|versions?\s+(?:from|since|after)\s+v?\d[\w.]*)"
)
_FROM: Final = (
    r"(?:(?:as\s+of|starting|beginning|effective)\s+(?:\w+\s+){0,3}?v?\d[\w.-]*"
    r"|(?:from|since|after)\s+(?:the\s+)?(?:(?:v|ver|versions?|releases?)\.?\s*"
    r"|(?:\w+\s+){0,2}?)\d[\w.-]*)(?:\s+(?:on|onwards?|\d{4}))?"
)
_GRANT: Final = (
    r"(?:licen[cs]ed|released|distributed|available|provided|offered|published)"
    r"(?:\s+only)?\s+under\b"
)
_LINK: Final = r"(?:\s+(?:is|are|was|has\s+been|will\s+be))?(?:\s+only)?"

# A grant from then on. What follows it names the licence.
_RE_FROM_THEN: Final = re.compile(
    rf"(?:{_FROM},?\s+(?:{_WORK}{_LINK}\s+)?{_GRANT}"
    rf"|{_VERSIONS}{_LINK}\s+{_GRANT}"
    rf"|(?:{_WORK}\s+(?:is|are)\s+)?now\s+(?:only\s+)?{_GRANT}"
    rf"|(?:{_WORK}{_LINK}\s+)?relicen[cs]ed\s+(?:from\s+(?:\S+\s+){{1,4}}?)?"
    r"(?:under|to|as)\b"
    r"|(?:we\s+)?(?:have\s+)?(?:changed|switched|moved)\s+(?:the\s+|our\s+|its\s+)?"
    r"(?:licen[cs]e\s+)?(?:from\s+(?:\S+\s+){1,4}?)?to\b)",
    _FLAGS,
)
# A grant of the work, and the time after it ("as of version 3").
_RE_GRANT: Final = re.compile(rf"(?:{_WORK}{_LINK}\s+)?{_GRANT}", _FLAGS)
_RE_FROM: Final = re.compile(rf"\b{_FROM}", _FLAGS)

# One that denies the choice itself, whatever it names.
_RE_CHOICE_DENIED: Final = re.compile(
    rf"(?:{_WORK}\s+(?:is|are)\s+)?no\s+longer\s+(?:dual|multi)[- ]?licen[cs]ed\b"
    r"|(?:this|it|the\s+above|(?:this|the)\s+(?:choice|dual[- ]licen[cs]\w+))"
    r"(?:\s+(?:choice|dual[- ]licen[cs]\w+))?\s+(?:is\s+)?no\s+longer"
    r"\s+(?:appl(?:y|ies)|valid|true|offered|available)\b(?!\s+(?:for|to|under)\b)",
    _FLAGS,
)
# One that denies a licence: ends the choice where the choice offers it.
_RE_LICENCE_DENIED: Final = re.compile(
    rf"(?:{_WORK}\s+(?:is\s+)?)?no\s+longer\s+(?:{_GRANT}|under\b|uses?\b)"
    r"(?P<under>.{0,80}?)(?:\blicen[cs]es?)?[.!]?"
    r"|the\s+(?P<subject>\w.{0,60}?)(?:\s+licen[cs]e)?\s+(?:is\s+)?no\s+longer"
    r"\s+(?:appl(?:y|ies)|valid|offered|available)\b.{0,40}",
    _FLAGS,
)
# An opening word that says nothing ("Update: we no longer ...").
_RE_OPENING: Final = re.compile(
    r"(?:(?:[-+>]+|\d+[.)])\s*)?(?:(?:note|update|news|notice|important)\s*[:,-]\s*)?"
    r"(?:note\s+that\s+)?",
    _FLAGS,
)
# A list item is a sentence of its own.
_RE_ITEM: Final = re.compile(r"\n[ \t]*(?=(?:[-+*]|\d+[.)])[ \t])", re.ASCII)

_RE_NAME: Final = re.compile(r"(?<![\w.-])[A-Za-z0-9]+(?:[.-]\w+)*", re.ASCII)
# A licence family that a sentence names in words, not as an ID.
_RE_FAMILY: Final = re.compile(
    r"[al]?gpl|gnu\b|bsd|mpl|mozilla|apache|boost|eclipse|epl", re.IGNORECASE
)
_GNU: Final = ("gnu", "gpl", "agpl", "lgpl", "gplv", "agplv", "lgplv")

#: The longest heading over the terms of some versions, and how far past a
#: grant its licence is read, in characters.
HEADING: Final = 60
_REACH: Final = 80


def ended(text: str, statements: list[str], listed: Callable[[str], bool]) -> bool:
    """Whether a sentence of *text* outside the *statements* of its choice
    ends the choice. *listed* tells whether a word is an ID of the List."""
    offer = frozenset(re.findall("[a-z]+|[0-9]+", " ".join(statements).lower()))

    def names(words: str) -> tuple[bool, bool]:
        return _names(words, offer, listed)

    first = min(text.find(statement) for statement in statements)
    before, after = text[:first], text[first:]
    for statement in statements:
        after = after.replace(statement, "\n\n")
    if any(_ends(s, over, names) for t in (before, after) for over, s in _pairs(t)):
        return True
    # Only after it: a "may also be" is beside the grant before.
    return any(
        (grant := _RE_GRANT.search(sentence)) is not None
        and grants_the_work(sentence)
        and names(sentence[grant.end() :]) == (False, True)
        for _, sentence in _pairs(after)
    )


def _ends(sentence: str, over: str, names: Callable[[str], tuple[bool, bool]]) -> bool:
    """Whether *sentence* denies the choice, or grants the work another
    licence from then on, by its own words or the heading *over* it."""
    if _RE_CHOICE_DENIED.match(sentence):
        return True
    denial = _RE_LICENCE_DENIED.fullmatch(sentence)
    if denial and names(denial["under"] or denial["subject"] or "") == (True, False):
        return True
    grant = _RE_FROM_THEN.match(sentence)
    if grant is None and (grant := _RE_GRANT.match(sentence)):
        heading = len(over) <= HEADING and _RE_FROM.match(over) is not None
        if not heading and not _RE_FROM.search(sentence, grant.end()):
            return False
    if grant is None:
        return False
    licence = sentence[grant.end() : grant.end() + _REACH]
    return names(re.split(r"\bfrom\b", licence, maxsplit=1)[0]) == (False, True)


def _names(
    words: str, offer: frozenset[str], listed: Callable[[str], bool]
) -> tuple[bool, bool]:
    """Whether *words* name a licence that the words of the *offer* name, and
    one that they do not."""
    inside = outside = False
    for word in _RE_NAME.findall(words):
        family = _RE_FAMILY.match(word)
        if not (family or listed(word)):
            inside = inside or (word.isupper() and word.lower() in offer)
            continue
        name = family[0].lower() if family else re.split("[-.]", word)[0].lower()
        # "GPLv2+" is the words "gplv" and "2".
        same = _GNU if name in _GNU else (name, f"{name}v")
        inside = inside or not offer.isdisjoint(same)
        outside = outside or offer.isdisjoint(same)
    return inside, outside


def _pairs(text: str) -> Iterator[tuple[str, str]]:
    """Each sentence of *text*, list items apart, after the one before it.
    Marks and line breaks are one space, opening words are left off."""
    over, at = "", 0
    ends = sorted({m.end() for r in (SENTENCE_END, _RE_ITEM) for m in r.finditer(text)})
    for end in (*ends, len(text)):
        sentence = " ".join(MARKS.sub(" ", text[at:end]).split())
        if opening := _RE_OPENING.match(sentence):
            sentence = sentence[opening.end() :]
        yield over, sentence
        over = sentence or over
        at = end
