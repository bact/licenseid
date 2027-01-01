# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Whether an "or" joins two names of one licence, which is no choice:
"the Modified BSD License (also known as New or Revised or 3-Clause BSD)".

For the phrase row "under a or b" of :mod:`licenseid.choicenotice`, whose
"or" has no "dual" or "either" beside it. Fail closed: each word up to the end
of the last name is a word of the names of that one licence or of a list of
plain words, else the sentence is a choice still ("BSD or BSD Clear"). A
choice missed gives half of it; a name missed gives no answer.
"""

import re
from typing import Final

_SEP: Final = r"[\s*#/\"'()-]+"
_GPL: Final = rf"(?:(?:General{_SEP})?Public{_SEP}Licen[cs]e|L?GPL)(?![a-uw-z])"
_LESSER: Final = r"(?:Lesser|Library)"

# In this order, what is no name, then each spelled-out name as its token.
_REWRITES: Final = tuple(
    (re.compile(pattern, re.IGNORECASE | re.ASCII), token)
    for pattern, token in (
        (r"\]\([^)\s]*\)|\b(?:https?://|www\.)[^\s>)\]]*|\[\d+\]", " "),
        # What a licence is like is no name of it ("equivalent to the MIT").
        (r"\b\w+-(?:in)?compatible\b", " "),
        (
            r"\b(?:equivalent|similar|(?:in)?compatible|comparable|simpler)\b[^,;()]*",
            " ",
        ),
        (r"(?<![\w.])(?:19|20)\d\d(?![\w.]*\d)", " "),
        (rf"\b(?:GNU{_SEP})?Affero{_SEP}{_GPL}", " AGPL "),
        (
            rf"\b(?:GNU{_SEP})?{_LESSER}(?:{_SEP}or{_SEP}{_LESSER})?{_SEP}{_GPL}",
            " LGPL ",
        ),
        (
            rf"\bGNU{_SEP}(?!L?GPL){_GPL}|\bGeneral{_SEP}Public{_SEP}Licen[cs]e\b",
            " GPL ",
        ),
        (rf"\bGNU{_SEP}(?=[AL]?GPL)", " "),
        (rf"\bBerkeley{_SEP}Software{_SEP}Distribution\b", " "),
        (rf"\bBSD{_SEP}(?:Zero|0){_SEP}Clause\b", " 0BSD "),
        (rf"\b(?:Zero|0){_SEP}Clause{_SEP}BSD\b", " 0BSD "),
        (r"\bzlib/libpng\b", " Zlib "),
        (r"\bBSD(?: Licen[cs]e)? 2\.0\b", " new BSD "),
    )
)
_SAME: Final = {
    "Boost": "BSL",
    "Eclipse": "EPL",
    "Mozilla": "MPL",
    "UNLICENSE": "Unlicense",
    "zlib": "Zlib",
}
# A family of ``choicenotice``'s row, a number, or a word.
_RE_TOKEN: Final = re.compile(
    r"(?P<name>(?<![A-Za-z0-9])(?:MIT|ISC|0BSD|BSD|Apache|[AL]?GPL|GNU|MPL|Mozilla"
    r"|EPL|Eclipse|CC0|Zlib|zlib|Boost|BSL|Unlicense|UNLICENSE|WTFPL|Artistic)"
    r"(?=v?\d|(?![A-Za-z])))|(?P<number>\d+(?:\.\d+)*)|[Xx]11|[^\W\d_]+"
)
# The clauses a name of the BSD licence says in a word.
_CLAUSES: Final = {
    "one": "1",
    "two": "2",
    "simplified": "2",
    "freebsd": "2",
    "three": "3",
    "new": "3",
    "revised": "3",
    "modified": "3",
    "four": "4",
    "original": "4",
    "old": "4",
}
_OF_A_NAME: Final = {
    "Apache": {"al", "alv", "asl", "aslv", "software", "foundation", "asf"},
    "BSD": {"clause", "clauses", "berkeley", *_CLAUSES},
    "BSL": {"software"},
    "CC0": {"creative", "commons", "zero", "universal", "domain", "dedication"},
    "ISC": {"iscl", "openbsd", "internet", "systems", "consortium"},
    "MIT": {"expat", "x11"},
    "0BSD": {"clause", "zero"},
}
_PLAIN: Final = frozenset(
    [
        "a",
        "aka",
        "also",
        "alternatively",
        "an",
        "and",
        "any",
        "as",
        "at",
        "available",
        "be",
        "by",
        "called",
        "either",
        "file",
        "follows",
        "found",
        "i",
        "e",
        "in",
        "is",
        "it",
        "known",
        "later",
        "licence",
        "license",
        "named",
        "newer",
        "of",
        "only",
        "or",
        "osi",
        "approved",
        "project",
        "public",
        "published",
        "see",
        "spdx",
        "stated",
        "sometimes",
        "s",
        "short",
        "spdx",
        "terms",
        "that",
        "the",
        "this",
        "to",
        "under",
        "v",
        "version",
        "which",
        "january",
        "february",
        "march",
        "april",
        "may",
        "june",
        "july",
        "august",
        "september",
        "october",
        "november",
        "december",
    ]
)
# What may follow the last name over a mark, or behind its "License".
_VERSION: Final = frozenset({"v", "version"})
_GOES_ON: Final = _VERSION | {"only", "with", "without"}
_RE_STOP: Final = re.compile(r"[.,;:()\[\]]")


def names_one_licence(words: str) -> bool:
    """Whether *words*, the sentence after a "licensed under", name one
    licence however often: one family, and one version at most."""
    for pattern, token in _REWRITES:
        words = pattern.sub(token, words)
    tokens = _names(words)
    families = {_SAME.get(t["name"], t["name"]) for t in tokens if t["name"]}
    if len(families) != 1:
        return False
    family = families.pop()
    said = {t[0].lower() for t in tokens if not t["name"] and not t["number"]}
    if said - _PLAIN - _OF_A_NAME.get(family, set()) or {"only", "later"} <= said:
        return False
    numbers = {re.sub(r"\.0$", "", t["number"]) for t in tokens if t["number"]}
    if family == "BSD":
        numbers |= {_CLAUSES[word] for word in said & _CLAUSES.keys()}
    # "MIT-0" is another licence than the MIT.
    return len(numbers) <= (0 if family == "MIT" else 1)


def _names(words: str) -> "list[re.Match[str]]":
    """The tokens of *words* up to the end of the last name: its version and
    any word that goes on with it ("BSD-2-Clause-Patent", "GPL with ...")."""
    tokens = list(_RE_TOKEN.finditer(words))
    end = max((at for at, token in enumerate(tokens) if token["name"]), default=-1) + 1
    while 0 < end < len(tokens):
        before, token = tokens[end - 1], tokens[end]
        said = before[0].lower()
        marked = _RE_STOP.search(words, before.end(), token.start()) is not None
        count = token["number"] is not None or token[0].lower() in _CLAUSES
        if said in _VERSION:
            goes_on = token["number"] is not None
        elif marked or said in {"license", "licence"}:
            # "BSD (four clause)", but not "BSD, 1990 by two authors".
            goes_on = token[0].lower() in _GOES_ON or (
                count and words[before.end() : token.start()].strip() in {"", "("}
            )
        else:
            goes_on = True
        if not goes_on:
            break
        end += 1
    return tokens[:end]
