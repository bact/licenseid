# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Whether a text denies the licence it names, or names it for the past:
"not licensed under the MIT License", "no longer MIT", "previously released
under the Apache License". Such a licence is no answer, unless the text also
names it where it does not deny it ("The logo is not covered by the MIT
License", beside a grant). Standard library only.

The words are read back from the licence, or from the verb that grants it:
the words of a grant ("licensed under the terms of the"), then a word that
denies it. Any other word between ends the reading ("not affiliated with
Foo, licensed under MIT"), and so does a full stop, a comma, a semicolon or
a blank line. "Not only" denies nothing. A past tense alone ("was released
under") is how many a work states its licence of now, so it is no denial;
in a sentence that opens with the versions or the time of before it is
("Before 1.1, Foo was licensed under", "Older versions are released under").
"""

import re
from collections.abc import Collection
from typing import Final

# White space, and the marks of a comment, a list or emphasis; no blank line
# (nor one of comment marks alone): a paragraph of its own.
_GAP: Final = r"(?:(?!\n[ \t*#/>]*\n)[\s*#/>_])+"
_DENIAL: Final = (
    r"(?:\b(?:not|never|no\s+longer|nor|neither|cannot|formerly|previously"
    r"|originally|initially|(?:was|were)\s+once|used\s+to\s+be)|n['\u2019]t)"
)
_GRANT_WORD: Final = (
    r"(?:be|been|being|is|are|(?:(?:never|ever)\s+)?(?:was|were),?|use[ds]?|this"
    r"|it|copy|copied|modify|modified|currently|\(?yet\)?|itself|also|explicitly|made"
    r"|(?:re|sub|dual[- ]?)?licen[cs](?:ed|ing)|released?|(?:re)?distributed?"
    r"|available|covered|offered|provided|published|governed|subject|to|under|by"
    r"|the|an?|terms|conditions|of|and|or|either|gnu|original|permissive|standard)"
)
# The versions of before, as the first words of a sentence or an item: "Before
# (and including) foo 1.1, the package was", "In the past, Foo was", "Older
# versions are". In its middle such words say something else: "supports up to
# 100 users and is", "works with older versions and is".
_START: Final = r"(?:^|[.;:!?)]\s|(?<!\s)\s*\n[ \t]*(?:\n|[*#/>-]))[\s*#/>(-]{0,20}"
_NUMBER: Final = r"(?:(?!\.\s|[,;]|\n\s*\n)\D){0,40}\d(?:\w|\.(?=\w))*"
_WORK: Final = r",?(?:(?!\.\s|[,;]|\n\s*\n|\b(?:and|is|are)\b)[\s\S]){0,60}?"
_BEFORE: Final = (
    rf"(?:{_START}(?:(?:(?:before|until|prior\s+to|up\s+to)\b{_NUMBER}"
    rf"|in\s+the\s+past\b){_WORK}\b(?:was|were)"
    r"|(?:(?:the|all|its)\s+)?(?:(?:older|earlier|previous|prior|old)\s+"
    r"(?:versions?|releases?)(?:\s+of\s+\S+)?"
    rf"|(?:versions?|releases?)\s+(?:before|until|prior\s+to|up\s+to)\b{_NUMBER})"
    r"\s+(?:was|were|is|are)))"
)
_RE_DENIED: Final = re.compile(
    rf"(?:{_DENIAL}|{_BEFORE})(?:{_GAP}{_GRANT_WORD}(?!\w)){{0,12}}"
    rf"(?:{_GAP})?[\"'`\[(*_]*$",
    re.IGNORECASE | re.ASCII,
)
_RE_URL: Final = re.compile(r"https?://\S+", re.IGNORECASE)
_RE_WORD: Final = re.compile(r"[^\W_]+")
# Where the clause of a denied name ends: a mark before white space, a
# closing bracket, a blank line, a "but".
_RE_CLAUSE_END: Final = re.compile(
    r"[.,;](?=\s|$)|\)|\n\s*\n|\bbut\b", re.IGNORECASE | re.ASCII
)
# A verb read from its middle: "licensed" of "relicensed".
_RE_PREFIX: Final = re.compile(r"(?:re|sub|dual[- ]?)$", re.IGNORECASE | re.ASCII)

#: How far back a denial is looked for, in characters: a line or two.
REACH: Final = 200


def denied(text: str, at: int) -> bool:
    """Whether the words of *text* before *at*, where a licence is named or
    granted, deny it or put it in the past."""
    prefix = _RE_PREFIX.search(text, max(0, at - REACH), at)
    end = prefix.start() if prefix else at
    # Not a slice: the "^" of _START is the start of the text.
    return _RE_DENIED.search(text, max(0, at - REACH), end) is not None


def denies_name(text: str, name: Collection[str]) -> bool:
    """Whether *text*, a short one, denies the licence that the words *name*
    (lower case) name: it writes one of them only where it denies it ("not
    MIT"; not the "GNU" of "GNU GPL v3. Not the GNU Affero GPL")."""
    said: set[str] = set()
    refused: set[str] = set()
    end = 0  # of the clause a denial reaches
    # An address beside the denial says which licence is meant, not a grant.
    words = _RE_URL.sub(lambda url: " " * len(url[0]), text)
    for word in _RE_WORD.finditer(words):
        found = word[0].lower()
        if found not in name:
            continue
        if word.start() >= end and denied(text, word.start()):
            stop = _RE_CLAUSE_END.search(text, word.start())
            end = stop.start() if stop else len(text)
        (refused if word.start() < end else said).add(found)
    return not refused <= said
