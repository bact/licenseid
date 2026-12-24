# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Whether an input that states a choice of licences also ends it: "This
project is dual-licensed under the MIT License and the Apache License. ...
As of version 2.0, foo is licensed under the GPL-3.0-only." Such a choice is
of an older version, so it is no answer.

Three kinds of sentence end it: one that says so ("is no longer
dual-licensed", "This no longer applies"); one that grants from a version or a
date on, or now ("As of version 2.0", "is now licensed under", "has been
relicensed"); and one that grants the whole work a licence the choice does not
offer, after it ("This project is licensed under the ISC license."). A grant of a part
("The bundled font is licensed under"), or of the versions before, ends
nothing.
"""

import re
from collections.abc import Callable, Iterator
from typing import Final

from licenseid.choicelines import MARKS, SENTENCE_END
from licenseid.choicenotice import grants_the_work

__all__ = ["ended"]

_GRANT: Final = (
    r"(?:(?:licen[cs]ed|released|distributed|available|provided|offered|published)"
    r"\s+(?:\w+\s+){0,2}?under|licen[cs]e\s+(?:is|was|has|changed))\b"
)
# One that says so ("you may no longer" is a licence text's own). A licence or
# the choice is what ends: "Python 2 is no longer supported" speaks of neither.
_RE_NO_LONGER: Final = re.compile(
    r"\bno\s+longer\s+(?:appl(?:y|ies)\b|valid\b|true\b)"
    r"|\bno\s+longer\s+(?:\w+\s+)?under\s+(?!any\b)"
    r"|\bno\s+longer\b.{0,60}?licen[cs]"
    r"|licen[cs]es?\s+(?:is|are)\s+no\s+longer\b",
    re.IGNORECASE | re.ASCII,
)
# One that grants from then on, the time before the grant or after it.
_FROM: Final = (
    r"\b(?:(?:as\s+of|starting|beginning|effective)\b|(?:from|since|after)\s+"
    r"(?:the\s+)?(?:v(?:ersion|er)?\.?|releases?)(?=\s*\d)).{0,30}?\d"
)
_RE_FROM_THEN: Final = re.compile(
    rf"{_FROM}.{{0,80}}?\b{_GRANT}|\b{_GRANT}.{{0,80}}?{_FROM}"
    r"|\bnow\s+(?:\w+\s+)?(?:licen[cs]ed|released|distributed|available)\s+under\b"
    r"|\b(?:has|have|was|were|been|is)\s+relicen[cs]ed\b"
    r"|\b(?:changed|switched|moved)\s+(?:\w+\s+){0,3}?licen[cs]e\b",
    re.IGNORECASE | re.ASCII,
)
# A heading of the versions from then on, over a grant.
_RE_FROM: Final = re.compile(_FROM, re.IGNORECASE | re.ASCII)
_RE_GRANT: Final = re.compile(rf"\b{_GRANT}", re.IGNORECASE | re.ASCII)
# The first part of a word that may name a licence ("Apache" of "Apache-2.0").
_RE_NAME: Final = re.compile(r"(?<![\w.-])[A-Za-z0-9]+(?:[.-]\w+)*", re.ASCII)
_RE_FAMILY: Final = re.compile(r"[al]?gpl|bsd|mpl|mozilla|apache", re.IGNORECASE)

#: The longest heading over the terms of some versions, in characters.
HEADING: Final = 60


def ended(text: str, statements: list[str], listed: Callable[[str], bool]) -> bool:
    """Whether a sentence of *text* outside the *statements* of its choice
    ends the choice. *listed* tells whether a word is an ID of the List."""
    offered = " ".join(statements).lower()
    first = min(text.find(statement) for statement in statements)
    before, after = text[:first], text[first:]
    for statement in statements:
        after = after.replace(statement, "\n\n")
    if any(_ends(s, over) for part in (before, after) for over, s in _pairs(part)):
        return True
    # Only after it: a "may also be" is beside the grant before.
    return any(
        _RE_GRANT.search(sentence) is not None
        and grants_the_work(sentence)
        and _names_another(sentence, offered, listed)
        for sentence in _sentences(after)
    )


def _ends(sentence: str, over: str) -> bool:
    """Whether *sentence* says that a choice ended, or grants from then on, by
    its own words or those of the heading *over* it."""
    if _RE_NO_LONGER.search(sentence) or _RE_FROM_THEN.search(sentence):
        return True
    heading = len(over) <= HEADING and _RE_FROM.search(over) is not None
    return heading and _RE_GRANT.search(sentence) is not None


def _pairs(text: str) -> Iterator[tuple[str, str]]:
    """Each sentence of *text* after the one before it."""
    over = ""
    for sentence in _sentences(text):
        yield over, sentence
        over = sentence or over


def _names_another(sentence: str, offered: str, listed: Callable[[str], bool]) -> bool:
    """Whether *sentence* names a licence by an ID or a family that the words
    *offered* (lower case) do not hold."""
    for word in _RE_NAME.findall(sentence):
        family = _RE_FAMILY.match(word)
        name = family[0].lower() if family else re.split("[-.]", word)[0].lower()
        if not (family or listed(word)) or name in offered:
            continue
        if not (name.endswith("gpl") and "general public" in offered):
            return True
    return False


def _sentences(text: str) -> Iterator[str]:
    """The sentences of *text*, the marks and line breaks in each one space."""
    at = 0
    for end in (*(m.end() for m in SENTENCE_END.finditer(text)), len(text)):
        yield " ".join(MARKS.sub(" ", text[at:end]).split())
        at = end
