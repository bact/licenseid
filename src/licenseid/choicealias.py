# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Whether an "or" joins two names of one licence, which is no choice:
"the Modified BSD License (also known as New or Revised or 3-Clause BSD)".

For the phrase row "under a or b" of :mod:`licenseid.choicenotice`, whose
"or" has no "dual" or "either" beside it. Fail closed: each word up to the end
of the last name, and after any "or" behind it, is a word of the names of that
one licence or of a list of plain words, else the sentence is a choice still
("BSD or BSD Clear"). A choice missed gives half of it; a name missed gives no
answer.
"""

import re
from itertools import pairwise
from typing import Final

_SEP: Final = r"[\s*#/\"'()-]+"
_GPL: Final = rf"(?:(?:General{_SEP})?Public{_SEP}Licen[cs]e|L?GPL)(?![a-uw-z])"
_LESSER: Final = r"(?:Lesser|Library)"
_LIKE: Final = r"\b(?:equivalent|similar|(?:in)?compatible|comparable|simpler)"
_MONTH: Final = (
    "(?:January|February|March|April|May|June|July|August|September|October"
    "|November|December)"
)

# In this order, what is no name, then each spelled-out name as its token.
_REWRITES: Final = tuple(
    (re.compile(pattern, re.IGNORECASE | re.ASCII), token)
    for pattern, token in (
        (r"\[\d+\]", " "),
        (r"\]\([^()\s]*\)|\b(?:https?://|www\.)[^\s>)\]]*", " address "),
        # What a licence is like is no name of it ("equivalent to the MIT").
        (r"\b\w+-(?:in)?compatible\b", " "),
        (rf"{_LIKE}\s+(?:to|with|than)\b[^,;()]*", " "),
        (rf"\b\d\d?\s+(?={_MONTH}\b)", " "),
        (r"(?<![\w.])(?:19|20)\d\d(?![\w.]*\d)", " "),
        (rf"\b(?:GNU{_SEP})?Affero{_SEP}{_GPL}", " AGPL "),
        (rf"\b{_LESSER}{_SEP}or{_SEP}{_LESSER}{_SEP}{_GPL}", " LGPL "),
        # The "Library" alone is version 2.0, no name of the Lesser GPL.
        (rf"\bLesser{_SEP}{_GPL}", " LGPL "),
        (
            rf"\bGNU{_SEP}(?!L?GPL){_GPL}|\bGeneral{_SEP}Public{_SEP}Licen[cs]e\b",
            " GPL ",
        ),
        (rf"\bGNU{_SEP}(?=[AL]?GPL)", " "),
        (rf"\bBerkeley{_SEP}Software{_SEP}Distribution\b", " "),
        (rf"\bBSD{_SEP}(?:Zero|0){_SEP}Clause\b", " 0BSD "),
        (rf"\b(?:Zero|0){_SEP}Clause{_SEP}BSD\b", " 0BSD "),
        (r"(?<=\d)\+", " later "),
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
    r"(?P<name>(?<![A-Za-z0-9])(?:MIT|ISC|0BSD|BSD|Apache|[AL]?GPL|MPL|Mozilla"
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
_GNU: Final = ("AGPL", "GPL", "LGPL")
_OF_A_NAME: Final = {
    "Apache": {"al", "alv", "asl", "aslv", "software", "foundation", "asf"},
    "BSD": {"clause", "clauses", "berkeley", *_CLAUSES},
    "BSL": {"software"},
    "CC0": {"creative", "commons", "zero", "universal", "domain", "dedication"},
    "ISC": {"iscl", "openbsd", "internet", "systems", "software", "consortium"},
    "MIT": {"expat", "x11"},
    "Zlib": {"libpng"},
    "0BSD": {"clause", "zero"},
    **{name: {"free", "software", "foundation", "fsf"} for name in _GNU},
}
_PLAIN: Final = frozenset(
    [
        "a",
        "address",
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
        "common",
        "commonly",
        "either",
        "file",
        "follows",
        "for",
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
        "often",
        "only",
        "open",
        "or",
        "osi",
        "approved",
        "permissive",
        "project",
        "public",
        "published",
        "referred",
        "s",
        "see",
        "short",
        "sometimes",
        "source",
        "spdx",
        "standard",
        "stated",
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
# Words between the last name and its version: "GPL license, either version 3".
_BEFORE_A_COUNT: Final = frozenset({"either", "licence", "license", "v", "version"})
_GOES_ON: Final = frozenset({"only", "plus", "with", "without"})
# Words of a variant, wherever they stand behind the last name.
_OF_A_VARIANT: Final = frozenset(
    [
        "acknowledgement",
        "acknowledgment",
        "attribution",
        "clarified",
        "clear",
        "exception",
        "patent",
    ]
)
_RE_STOP: Final = re.compile(r"[.,;:()\[\]]")


def names_one_licence(words: str) -> bool:
    """Whether *words*, the sentence after a "licensed under", name one
    licence however often: one family, and one version at most."""
    for pattern, token in _REWRITES:
        words = pattern.sub(token, words)
    tokens = list(_RE_TOKEN.finditer(words))
    names = [at for at, token in enumerate(tokens) if token["name"]]
    families = {_SAME.get(tokens[at][0], tokens[at][0]) for at in names}
    if len(families) != 1:
        return False
    family = families.pop()
    end = _end(words, tokens, names[-1] + 1)
    read = tokens[:end] + _offered(words, tokens[end:])
    said = [t[0].lower() for t in read if not t["name"] and not t["number"]]
    unknown = set(said) - _PLAIN - _OF_A_NAME.get(family, set())
    behind = {token[0].lower() for token in tokens[end:]}
    if unknown or behind & _OF_A_VARIANT or said.count("later") not in (0, len(names)):
        return False
    numbers = {re.sub(r"\.0$", "", t["number"]) for t in read if t["number"]}
    if family == "BSD":
        numbers |= {_CLAUSES[word] for word in said if word in _CLAUSES}
    # "MIT-0" is another licence than the MIT.
    return len(numbers) <= (0 if family == "MIT" else 1)


def _end(words: str, tokens: "list[re.Match[str]]", end: int) -> int:
    """Where the last name of *tokens*, whose family is before *end*, ends:
    with its version, over any mark ("BSD License, 2-clause"), and each word
    that goes on with it ("BSD-2-Clause-Patent", "GPL license with ...")."""
    named = True  # no mark and no "License" yet
    at = end
    while at < len(tokens):
        word = tokens[at][0].lower()
        named = named and not _RE_STOP.search(
            words, tokens[at - 1].end(), tokens[at].start()
        )
        if named or tokens[at]["number"] or word in _CLAUSES or word in _GOES_ON:
            end = at + 1
        elif word not in _BEFORE_A_COUNT:
            break
        named = named and word not in {"license", "licence"}
        at += 1
    return end


def _offered(words: str, tokens: "list[re.Match[str]]") -> "list[re.Match[str]]":
    """Those of *tokens*, behind the last name, that follow an "or" up to the
    next mark: a licence of no known family ("or the CDDL"), or an address."""
    found: list[re.Match[str]] = []
    after = False
    for before, token in pairwise(tokens):
        if _RE_STOP.search(words, before.end(), token.start()):
            after = False
        if after or before[0].lower() == "or":
            after = True
            found.append(token)
    return found
