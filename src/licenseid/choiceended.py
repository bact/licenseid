# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Whether an input that states a choice of licences also ends it: "This
project is dual-licensed under the MIT License and the Apache License. ...
As of version 2.0, foo is licensed under the GPL-3.0-only." Such a choice is
of an older version, so it is no answer.

Four kinds of sentence end it:

- one that denies the choice, or a licence it offers ("is no longer
  dual-licensed", "This no longer applies", "is no longer under the MIT
  License");
- one that grants the work a licence the choice does not offer from a version
  or a date on, or now ("As of version 2.0, foo is licensed under the
  GPL-3.0-only", "was relicensed under the ISC License");
- one after the choice that grants "this project" such a licence;
- those right after it that give each licence to a part of the work ("MIT for
  the library", "Apache-2.0 for the server").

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
    r"|(?!(?:documentation|this|that|you|which|and|or)\b)"
    r"[\w.-]{1,60}(?![\w.-]|\s+are\b))"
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
_LICENCE: Final = r"licen[cs]e"
_LINK: Final = r"(?:\s+(?:is|are|was|has\s+been|will\s+be))?(?:\s+only)?"
# "In March 2020, the project was later relicensed", "we have since relicensed".
_IN_YEAR: Final = r"(?:in|on|since)\s+(?:[\w,]+\s+){0,3}?\d{4},?\s+"
_SINCE: Final = (
    r"(?:\s+(?:is|are|was|were|has|have|had|will))?"
    r"(?:\s+(?:since|now|later|then|been|be)){0,2}"
)

# A grant from then on. What follows it names the licence.
_RE_FROM_THEN: Final = re.compile(
    rf"(?:{_FROM},?\s+(?:{_WORK}{_LINK}\s+)?{_GRANT}"
    rf"|{_VERSIONS}{_LINK}\s+{_GRANT}"
    rf"|(?:{_WORK}\s+(?:is|are)\s+)?now\s+(?:only\s+)?{_GRANT}"
    rf"|(?:{_IN_YEAR})?(?:{_WORK}{_SINCE}\s+)?relicen[cs]ed\s+"
    r"(?:from\s+(?:\S+\s+){1,4}?)?"
    r"(?:under|to|as)\b"
    rf"|(?:we\s+)?(?:have\s+)?changed\s+(?:the|our|its)\s+{_LICENCE}\s+"
    r"(?:from\s+(?:\S+\s+){1,4}?)?to\b)",
    _FLAGS,
)
# A grant of the work, and the time after it ("as of version 3").
_RE_GRANT: Final = re.compile(rf"(?:{_WORK}{_LINK}\s+)?{_GRANT}", _FLAGS)
_RE_ANY_GRANT: Final = re.compile(rf"\b{_GRANT}", _FLAGS)
_RE_FROM: Final = re.compile(rf"\b{_FROM}", _FLAGS)

# One that denies the choice itself.
_CHOICE: Final = r"(?:choice|dual[- ]licen[cs]\w+)"
_RE_CHOICE_DENIED: Final = re.compile(
    rf"(?:{_WORK}\s+(?:is|are)\s+)?no\s+longer\s+(?:dual|multi)[- ]?licen[cs]ed\b"
    rf"|(?:this|the)\s+{_CHOICE}\s+(?:is\s+)?no\s+longer"
    r"\s+(?:applies|valid|offered|available)\b",
    _FLAGS,
)
# "This no longer applies since version 2.0.": of the choice only right after
# it, and with no more words than a time.
_RE_THIS_DENIED: Final = re.compile(
    rf"(?:this|the\s+above)\s+no\s+longer\s+applies(?:\s+{_FROM})?[.!]?", _FLAGS
)
# One that denies a licence: ends the choice where the choice offers it. Not
# "no longer under the MIT License only" (or "alone"), which says why there is
# a choice.
_RE_LICENCE_DENIED: Final = re.compile(
    rf"(?:{_WORK}\s+(?:is\s+)?)?no\s+longer\s+(?:(?:licen[cs]ed|released"
    r"|distributed|available)\s+under\b(?P<under>"
    r"(?:(?!\s(?:only|alone|just|but)\b).){0,80})"
    rf"|(?:uses?|offers?)\s+(?P<used>.{{0,60}}?)\s+{_LICENCE}[.!]?)"
    rf"|the\s+(?P<subject>\w.{{0,60}}?)\s+{_LICENCE}\s+(?:is\s+)?no\s+longer"
    r"\s+(?:applies|valid|offered|available)\b.{0,40}",
    _FLAGS,
)
# The words of a licence's own name in one: "the bundled Apache license" and
# "a dependency under the MIT license" are of a part.
_RE_OWN: Final = re.compile(
    r"(?:(?:the|a|an|our|its)\s+)?(?:old\s+)?[A-Z0-9][\w.,+-]*"
    r"(?:\s+v?[A-Z0-9][\w.,+-]*){0,5}",
    re.ASCII,
)
# An opening word that says nothing ("Update: we no longer ...").
_RE_OPENING: Final = re.compile(
    r"(?:(?:[-+>]+|\d+[.)])\s*)?(?:(?:note|update|news|notice|important)\s*[:,-]\s*)?"
    r"(?:note\s+that\s+)?",
    _FLAGS,
)
# A list item is a sentence of its own.
_RE_ITEM: Final = re.compile(r"\n[ \t]*(?=(?:[-+*]|\d+[.)])[ \t])", re.ASCII)

# Not "GPL-compatible", "BSD-style".
_RE_NAME: Final = re.compile(
    r"(?<![\w.-])(?!\w+-(?:compatible|style|like)\b)[A-Za-z0-9]+(?:[.-]\w+)*",
    re.ASCII,
)
# The GNU licences by their names, as their short ones; "GNU" alone is none
# ("available under GNU/Linux").
_RE_GNU: Final = re.compile(
    r"\b(?:gnu\s+)?(?:(affero|lesser|library)\s+(?:gnu\s+)?)?"
    r"(?:general\s+public|gpl)(?![\w-]|\.\w)",
    _FLAGS,
)
_GNU: Final = {"affero": " agpl ", "lesser": " lgpl ", "library": " lgpl "}
# A licence family that a sentence names in words, not as an ID, and the one
# name of two that mean one ("Boost Software License 1.0", "BSL-1.0").
_RE_FAMILY: Final = re.compile(
    r"[al]?gpl|bsd|bsl|mpl|mozilla|apache|boost|eclipse|epl", re.IGNORECASE
)
_SAME: Final = {"boost": "bsl", "eclipse": "epl", "mozilla": "mpl"}
# Where the licence a grant names ends: more words are of something else
# ("under these terms, not the GPL").
_RE_CUT: Final = re.compile(r"[;,(]|\b(?:from|not|except|instead|because|as)\b", _FLAGS)
# A licence that is not open, by the name prose gives it. A name not known here
# ends nothing: "the Expat License" is MIT.
_RE_NOT_OPEN: Final = re.compile(
    r"\b(?P<name>business\s+source|server\s+side\s+public|elastic|functional\s+source"
    r"|sustainable\s+use|polyform|confluent|fair\s+source|commercial|proprietary"
    rf"|source[\s-]available)\s+(?:[\w-]+\s+){{0,2}}?{_LICENCE}\b",
    _FLAGS,
)
# What is granted without one: "under terms that need no commercial license".
_RE_NONE: Final = re.compile(r"\b(?:no|without|rather|that|which)\b", _FLAGS)
# A part of a work, by its noun: "the server", "everything else".
_PART: Final = (
    r"(?:(?:the|all|our|its)\s+)?(?:\w+\s+)?(?:back-?end|binar(?:y|ies)|bindings?"
    r"|cli|clients?|code|compiler|core|daemon|docs|documentation|engine|examples?"
    r"|front-?end|headers?|kernel|library|plugins?|runtime|sdk|servers?|tests?|tools?"
    r"|(?:everything|anything)\s+else|rest)"
)
# One licence for a part: "MIT for the library", "the server is under MIT",
# "Server: MIT". Not a reason ("MIT for simplicity") nor an option's name.
_RE_LICENCE_FOR: Final = re.compile(
    rf"(?P<licence>.{{2,50}}?)\s+for\s+(?P<part>{_PART})\.?", _FLAGS
)
_RE_PART_IS: Final = re.compile(
    rf"(?P<part>{_PART})(?::|\s+(?:is|are)(?:\s+licen[cs]ed)?(?:\s+under)?)"
    r"\s+(?P<licence>\w.{1,50})",
    _FLAGS,
)
_RE_AND: Final = re.compile(r",?\s+(?:and|but|while)\s+|[;,]\s+", _FLAGS)
# A name that is a licence's for sure: "available under Ruby 3" names none.
_RE_SURE: Final = re.compile(rf"{_LICENCE}|gpl|\w-\d", _FLAGS)

#: The longest heading over the terms of some versions, and how far past a
#: grant its licence is read, in characters.
HEADING: Final = 60
_REACH: Final = 80
#: How much after a choice is read for the parts it is of, in characters.
_PARTS: Final = 1000


def ended(text: str, statements: list[str], listed: Callable[[str], bool]) -> bool:
    """Whether a sentence of *text* outside the *statements* of its choice
    ends the choice. *listed* tells whether a word is an ID of the List."""
    offer = _named(" ".join(statements), _any)

    def names(words: str) -> set[str]:
        return _named(words, listed)

    first = min(text.find(statement) for statement in statements)
    before, after = text[:first], text[first:]
    for statement in statements:
        after = after.replace(statement, "\n\n")
    for part in (before, after):
        for over, sentence in _pairs(part):
            if _denies(sentence, over, offer, names) or _moves(
                sentence, over, offer, names
            ):
                return True
    if _of_parts(after, offer, names):
        return True
    # Only after it: a "may also be" is beside the grant before.
    return any(
        (grant := _RE_ANY_GRANT.search(sentence)) is not None
        and grants_the_work(sentence)
        and _another(sentence, grant, offer, names)
        for _, sentence in _pairs(after)
    )


def _denies(
    sentence: str, over: str, offer: set[str], names: Callable[[str], set[str]]
) -> bool:
    """Whether *sentence* denies the choice, or a licence of its *offer*;
    *over* is the sentence before, empty right after the choice."""
    if _RE_CHOICE_DENIED.match(sentence):
        return True
    if not over and _RE_THIS_DENIED.fullmatch(sentence):
        return True
    denial = _RE_LICENCE_DENIED.fullmatch(sentence)
    if denial is None:
        return False
    own = denial["used"] or denial["subject"]
    if own and not _RE_OWN.fullmatch(own):
        return False
    denied = names(denial["under"] or own or "")
    return bool(denied) and denied <= offer


def _moves(
    sentence: str, over: str, offer: set[str], names: Callable[[str], set[str]]
) -> bool:
    """Whether *sentence* grants the work another licence from then on, by its
    own words or the heading *over* it."""
    grant = _RE_FROM_THEN.match(sentence)
    if grant is None and (grant := _RE_GRANT.match(sentence)):
        heading = len(over) <= HEADING and _RE_FROM.match(over) is not None
        if not heading and not _RE_FROM.search(sentence, grant.end()):
            return False
    return grant is not None and _another(sentence, grant, offer, names)


def _another(
    sentence: str,
    grant: re.Match[str],
    offer: set[str],
    names: Callable[[str], set[str]],
) -> bool:
    """Whether the licence that *grant* names in *sentence* is one the *offer*
    does not hold."""
    licence = sentence[grant.end() : grant.end() + _REACH]
    licence = _RE_CUT.split(licence, maxsplit=1)[0]
    if "licens" not in grant[0].lower() and not _RE_SURE.search(licence):
        return False
    named = names(licence)
    if named:
        return named.isdisjoint(offer)
    closed = _RE_NOT_OPEN.search(_RE_NONE.split(licence, maxsplit=1)[0])
    return closed is not None and _named(closed["name"], _any).isdisjoint(offer)


def _of_parts(after: str, offer: set[str], names: Callable[[str], set[str]]) -> bool:
    """Whether the first paragraph *after* a choice gives two licences of its
    *offer* each to a part of the work, so that it is no choice."""
    parts: dict[str, set[str]] = {}
    for _, sentence in _pairs(after.lstrip()[:_PARTS].split("\n\n", maxsplit=1)[0]):
        for clause in _RE_AND.split(sentence):
            found = _RE_LICENCE_FOR.fullmatch(clause) or _RE_PART_IS.fullmatch(clause)
            named = names(found["licence"]) if found else set()
            if found and len(named) == 1:
                for licence in named & offer:
                    parts.setdefault(licence, set()).add(found["part"].lower())
    # Two licences for the same part are a choice still.
    return len({frozenset(of) for of in parts.values()}) > 1


def _any(_: str) -> bool:
    return True


def _named(words: str, listed: Callable[[str], bool]) -> set[str]:
    """The licences that *words* name, each by the first part of its name in
    lower case ("apache", "gpl", "mit")."""
    words = _RE_GNU.sub(lambda m: _GNU.get((m[1] or "").lower(), " gpl "), words)
    found: set[str] = set()
    for word in _RE_NAME.findall(words):
        family = _RE_FAMILY.match(word)
        if family or listed(word):
            name = (family[0] if family else re.split("[-.]", word)[0]).lower()
            found.add(_SAME.get(name, name))
    return found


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
