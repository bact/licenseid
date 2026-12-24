# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Whether a text denies the licence it names, or names it for the past:
"not licensed under the MIT License", "no longer MIT", "previously released
under the Apache License". Such a licence is no answer. Standard library
only.

The words are read back from the licence, or from the verb that grants it:
the words of a grant ("licensed under the terms of the"), then a word that
denies it. Any other word between ends the reading ("not affiliated with
Foo, licensed under MIT"), and so does a full stop, a comma or a semicolon.
"Not only" denies nothing. A past tense alone ("was released under") is how
many a work states its licence of now, so it is no denial; with a "before" or
an "until" in its sentence it is ("Before 1.1, Foo was licensed under").
"""

import re
from collections.abc import Collection
from typing import Final

# White space, and the marks of a comment, a list or emphasis.
_GAP: Final = r"[\s*#/>_]+"
_DENIAL: Final = (
    r"(?:\b(?:not|never|no\s+longer|nor|neither|cannot|formerly|previously"
    r"|originally|initially|used\s+to\s+be)|n['\u2019]t)"
)
_GRANT_WORD: Final = (
    r"(?:be|been|being|is|are|use[ds]?|this|it|currently|now|yet|itself|also"
    r"|explicitly|made"
    r"|(?:re|sub|dual[- ]?)?licen[cs](?:ed|ing)|released?|(?:re)?distributed?"
    r"|available|covered|offered|provided|published|governed|subject|to|under|by"
    r"|the|an?|terms|conditions|of|and|or|either|gnu)"
)
# "Before (and including) 1.1, the package was": one sentence, whose full stop
# has white space after it.
_BEFORE: Final = (
    r"(?:\b(?:before|until|prior\s+to)\b(?:(?!\.\s|;|\n\s*\n)[\s\S]){0,120}"
    r"\b(?:was|were))"
)
_RE_DENIED: Final = re.compile(
    rf"(?:{_DENIAL}|{_BEFORE})(?:{_GAP}{_GRANT_WORD}\b){{0,12}}[\s*#/>_\"'`\[(]*$",
    re.IGNORECASE | re.ASCII,
)
_RE_WORD: Final = re.compile(r"[^\W_]+")
# A verb read from its middle: "licensed" of "relicensed".
_RE_PREFIX: Final = re.compile(r"(?:re|sub|dual[- ]?)$", re.IGNORECASE | re.ASCII)

#: How far back a denial is looked for, in characters: a line or two.
REACH: Final = 200


def denied(text: str, at: int) -> bool:
    """Whether the words of *text* before *at*, where a licence is named or
    granted, deny it or put it in the past."""
    before = _RE_PREFIX.sub("", text[max(0, at - REACH) : at])
    return _RE_DENIED.search(before) is not None


def denies_name(text: str, name: Collection[str]) -> bool:
    """Whether *text*, a short one, denies a licence at one of the words
    *name* that name it (lower case)."""
    return any(
        word[0].lower() in name and denied(text, word.start())
        for word in _RE_WORD.finditer(text)
    )
