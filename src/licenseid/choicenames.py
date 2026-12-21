# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The licences the offer of a stated choice names (roadmap item 91).

Evidence only: where an offer (``choicenotice.offer_of``) names a licence
the input holds whole, by a word of its ID ("MIT", "BSD", "CC0", "OpenIB")
or by its List name up to its version ("Mozilla Public License"), each a
whole word and of the same version where it states one ("GPLv2" is no
GPL-3.0); and each other mention of a licence there (:func:`mentions`): an
ID ("Apache-2.0", "GPLv2"), a GNU acronym ("the GPL"), or a name of
capitalised words before "License" ("the Apache License"). A mention no held
text or GNU grant accounts for is a licence the input does not hold.
"""

import re
from functools import lru_cache
from typing import Final

__all__ = ["is_gnu", "mentions", "named_spans", "spaced"]

# The words of a licence ID that name it in prose ("BSD" of BSD-3-Clause,
# "CC0", "OpenIB" of Linux-OpenIB): three characters or more from a letter,
# not a word of a form.
_RE_ID_WORD: Final = re.compile(r"[A-Za-z][A-Za-z0-9]{2,}", re.ASCII)
_FORM_WORDS: Final = frozenset(
    {"clause", "only", "later", "linux", "with", "exception"}
)

# A version right after a name, "License" between or not: "v2", " 2.0",
# "-3", " Version 2", "(v2.1)", " License 1.1", ", version 2".
_VERSION: Final = (
    r"(?:(?:[\s(-]+licen[cs]e\b)?(?:[\s(-]*|[\s,(-]*(?=v))"
    r"(?:v(?:ersion)?\.?\s*)?(\d+(?:\.\d+)*))?"
)

# A List name up to its version ("Mozilla Public License" of "Mozilla
# Public License 2.0", "GNU Lesser General Public License" of "... v2.1
# only").
_RE_NAME_VERSION: Final = re.compile(
    r"\s+(?:v(?:ersion)?\s*)?\d.*", re.IGNORECASE | re.ASCII
)

# The version of an ID: "2.0" of GPL-2.0-only, "3" of BSD-3-Clause.
_RE_ID_VERSION: Final = re.compile(r"\d+(?:\.\d+)*", re.ASCII)

# Each mention of a licence: an ID with a version ("Apache-2.0",
# "BSD-3-Clause", "GPLv2"), a GNU acronym ("GPL", "LGPL"), or capitalised
# words before "License" ("MIT License", "GNU General Public License"). An ID
# starts after no dot, so a run of "a.a.a" is tried once.
_RE_MENTION: Final = re.compile(
    r"(?<![\w.])[A-Za-z][A-Za-z0-9.]*(?:-\d|v\d)[\w.+-]*"
    r"|\b(?:A|L)?GPL\b"
    r"|\b[A-Z][\w.+-]*(?:[ \t]+[A-Z][\w.+-]*){0,4}[ \t]+[Ll]icen[cs]e\b",
    re.ASCII,
)

# The words of a capitalised run that name no licence ("This Software
# License", "The Following License").
_GENERIC: Final = frozenset(
    {
        "a", "above", "an", "below", "both", "clause", "dual", "each", "either",
        "following", "free", "its", "license", "licence", "open", "original",
        "our", "same", "software", "source", "the", "their", "these", "this",
        "those", "two", "your",
    }
)  # fmt: skip

# A mention of a GNU licence.
_RE_GNU_WORDS: Final = re.compile(
    r"\b(?:GNU|(?:A|L)?GPL|General\s+Public)\b", re.IGNORECASE | re.ASCII
)

# Comment marks and white space, one space in an offer.
_RE_SPACES: Final = re.compile(r"[\s*#/]+")


def is_gnu(license_id: str) -> bool:
    """Whether *license_id* is a GNU licence: GPL, LGPL or AGPL."""
    return re.match(r"(?:A|L)?GPL-\d", license_id, re.IGNORECASE) is not None


@lru_cache(maxsize=256)
def _word_pattern(word: str) -> "re.Pattern[str]":
    """A whole word of an ID with the version after it, if any."""
    return re.compile(
        rf"(?<![A-Za-z0-9]){re.escape(word)}(?!(?!v\d)[A-Za-z]){_VERSION}",
        re.IGNORECASE | re.ASCII,
    )


def _same_version(license_id: str, stated: str | None) -> bool:
    """Whether a *stated* version ("2", "2.0") is that of *license_id*; any
    is where either has none."""
    own = _RE_ID_VERSION.search(license_id)
    if stated is None or own is None:
        return True
    mine = own.group()
    return (
        mine == stated
        or f"{mine}.".startswith(f"{stated}.")
        or (stated.startswith(f"{mine}."))
    )


def named_spans(license_id: str, name: str, offer: str) -> list[tuple[int, int]]:
    """Where *offer* (its marks one space) names *license_id* by a word of
    its ID or its List *name* up to its version, of the same version where
    it states one."""
    spans: list[tuple[int, int]] = []
    words = {w.lower() for w in _RE_ID_WORD.findall(license_id)} - _FORM_WORDS
    for word in words:
        for match in _word_pattern(word).finditer(offer):
            if _same_version(license_id, match.group(1)):
                spans.append(match.span())
    head = _RE_NAME_VERSION.sub("", name).strip()
    if " " in head:
        for match in _word_pattern(head).finditer(offer):
            if _same_version(license_id, match.group(1)):
                spans.append(match.span())
    return spans


def mentions(offer: str) -> list[tuple[int, int, bool]]:
    """Each mention of a licence in *offer* (its marks one space): its span
    and whether it is of a GNU licence."""
    found: list[tuple[int, int, bool]] = []
    for match in _RE_MENTION.finditer(offer):
        words = {w.lower() for w in match.group().split()}
        if words <= _GENERIC:
            continue
        found.append((*match.span(), _RE_GNU_WORDS.search(match.group()) is not None))
    return found


def spaced(offer: str) -> str:
    """*offer* with each run of white space and comment marks one space."""
    return _RE_SPACES.sub(" ", offer)
