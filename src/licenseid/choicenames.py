# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The licences the offer of a stated choice names (roadmap item 91).

Evidence only, read as a closed list: where an offer
(``choicenotice.offer_of``) names a licence the input holds whole, by each
word of its ID ("MIT", "BSD", "CC0", "OpenIB") or by its List name up to its
version ("Mozilla Public License"), each a whole word and of the same
version where it states one ("GPLv2" is no GPL-3.0, "the 2-clause BSD
license" no BSD-3-Clause); each GNU name in it (:func:`gnu_names`: "the
GNU General Public License", "GPLv2"); and the words left
(:func:`leftover`): each one not of :data:`FILLER` and no version of a
licence offered is a licence or a condition the reader does not know.
"""

import bisect
import re
from functools import lru_cache
from typing import Final

__all__ = [
    "FILLER",
    "gnu_family",
    "gnu_names",
    "is_gnu",
    "leftover",
    "named_spans",
    "same_versions",
    "spaced",
    "version_of",
]

# The words of a licence ID that name it in prose ("BSD" of BSD-3-Clause,
# "CC0", "OpenIB" of Linux-OpenIB): three characters or more from a letter,
# not a word of a form.
# A word starts the ID or follows a mark ("BSD" names no 0BSD).
_RE_ID_WORD: Final = re.compile(r"(?<![A-Za-z0-9])[A-Za-z][A-Za-z0-9]{2,}", re.ASCII)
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

# The version of an ID or a mention: "2.0" of GPL-2.0-only, "3" of
# BSD-3-Clause, "1.0" of CC0-1.0.
_RE_ID_VERSION: Final = re.compile(r"(?<![A-Za-z0-9])\d+(?:\.\d+)*", re.ASCII)

# A version written before a name: "the 2-clause BSD license", "version 3
# of the GPL".
_RE_VERSION_BEFORE: Final = re.compile(
    r"(?:\b(\d+(?:\.\d+)*)[- ]clause|\bv(?:ersion)?\.? ?(\d+(?:\.\d+)*) of"
    r"(?: the)?) $",
    re.IGNORECASE | re.ASCII,
)

#: The words an offer's list holds beside the names of its licences: none
#: names a licence ("the terms of the", "version", "as published by the Free
#: Software Foundation", "available from the file COPYING in the main
#: directory of this source tree", Xen's "when distributed separately from
#: the Linux kernel or incorporated into other software packages").
FILLER: Final = frozenset(
    {
        "a", "above", "also", "alternatively", "an", "and", "any", "applicable",
        "as", "at", "available", "be", "below", "both", "by", "can", "choice",
        "choose", "clause", "conditions", "copy", "copying", "directory", "distributed",
        "dual", "dual-licensed", "dually", "each", "either", "file", "files",
        "following", "foundation", "free", "from", "full", "in",
        "incorporated", "into", "is", "it", "its", "kernel", "later",
        "level", "licence", "licenced", "licences", "license", "licensed",
        "licenses", "linux", "main", "may", "modify", "of", "one", "only",
        "option", "or", "other", "packages", "provided", "published",
        "redistribute", "retained", "see", "separately", "software", "source",
        "terms", "that", "the", "this", "to", "top", "tree", "two", "under",
        "use", "used", "v", "version", "when", "with", "you", "your",
    }
)  # fmt: skip

# The words that qualify a name beside them, never one alone: "the
# OpenIB.org BSD license" names Linux-OpenIB, "the new BSD license" a BSD.
_QUALIFIERS: Final = frozenset(
    {"bsd", "modified", "new", "openib.org", "revised", "simplified"}
)

# What parts the names of an offer's list: "or", "and", a comma, ";", and
# the "|" between its clauses.
_RE_PART: Final = re.compile(r"\b(?:or|and)\b|[,;|]", re.IGNORECASE | re.ASCII)

# A word of an offer's list: a run from a letter or digit, its end marks off.
_RE_WORD: Final = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+'-]*", re.ASCII)

# A number ("2", "v2", "3-clause"), a version where it agrees with that of
# a licence offered.
_RE_NUMBER: Final = re.compile(
    r"v?(\d+(?:\.\d+)*)(?:-clause)?", re.IGNORECASE | re.ASCII
)

# The family of a mention of a GNU licence: LGPL, AGPL, else GPL.
_RE_GNU_WORDS: Final = re.compile(
    r"\b(?:GNU|(?:A|L)?GPL|General\s+Public)", re.IGNORECASE | re.ASCII
)
_RE_LESSER: Final = re.compile(r"\b(?:LGPL|Lesser|Library)", re.IGNORECASE | re.ASCII)
_RE_AFFERO: Final = re.compile(r"\b(?:AGPL|Affero)", re.IGNORECASE | re.ASCII)

# A name of a GNU licence: "GNU General Public License", "GNU Lesser
# General Public License", "GPL", "LGPL", "GPLv2", "GPL-2.0" (an "-only"
# after it is a word of FILLER), with the version after it.
_RE_GNU_NAME: Final = re.compile(
    r"(?<![\w.+-])(?:GNU[ -])?(?:(?:(?:Lesser|Library|Affero)[ -])?General[ -]"
    r"Public[ -]Licen[cs]e|(?:A|L)?GPL)(?!(?!v\d)[A-Za-z]|-[A-Za-z])" + _VERSION,
    re.IGNORECASE | re.ASCII,
)

# A web address: no licence is named in one ("apache.org/licenses/LICENSE-2.0").
_RE_URL: Final = re.compile(
    r"\b(?:https?|ftp)://\S*|\bwww\.\S*", re.IGNORECASE | re.ASCII
)

# A "/" between two words: "or" ("MIT/Apache-2.0", "BSD/GPLv2").
_RE_SLASH: Final = re.compile(r"(?<=[A-Za-z0-9])/(?=[A-Za-z])", re.ASCII)

# Comment marks and white space, one space in an offer.
_RE_SPACES: Final = re.compile(r"[\s*#/]+")


def is_gnu(license_id: str) -> bool:
    """Whether *license_id* is a GNU licence: GPL, LGPL or AGPL."""
    return re.match(r"(?:A|L)?GPL-\d", license_id, re.IGNORECASE) is not None


@lru_cache(maxsize=256)
def _word_pattern(word: str) -> "re.Pattern[str]":
    """A whole word of an ID with the version after it, if any; not a part
    of a longer name ("Attribution-ShareAlike", "BSD-licensed")."""
    return re.compile(
        rf"(?<![A-Za-z0-9]){re.escape(word)}(?!(?!v\d)[A-Za-z]|-[A-Za-z]){_VERSION}",
        re.IGNORECASE | re.ASCII,
    )


def _same_version(license_id: str, stated: str | None) -> bool:
    """Whether a *stated* version ("2", "2.0") is that of *license_id*: any
    where none is stated; none where the ID has none ("MIT-0" is no MIT)."""
    own = _RE_ID_VERSION.search(license_id)
    if stated is None:
        return True
    if own is None:
        return False
    return same_versions(own.group(), stated)


def _stated(offer: str, match: "re.Match[str]") -> str | None:
    """The version *match* of a name states, after it or before it."""
    if match.group(1) is not None:
        return match.group(1)
    before = _RE_VERSION_BEFORE.search(offer, max(0, match.start() - 40), match.start())
    return (before.group(1) or before.group(2)) if before else None


def _spans(
    license_id: str, pattern: "re.Pattern[str]", offer: str
) -> list[tuple[int, int]]:
    return [
        m.span()
        for m in pattern.finditer(offer)
        if _same_version(license_id, _stated(offer, m))
    ]


def named_spans(license_id: str, name: str, offer: str) -> list[tuple[int, int]]:
    """Where *offer* (its marks one space) names *license_id*: each word of
    its ID ("MIT" and "CMU" of MIT-CMU), or its List *name* up to its
    version, of the same version where it states one."""
    words = {w.lower() for w in _RE_ID_WORD.findall(license_id)} - _FORM_WORDS
    found = [_spans(license_id, _word_pattern(word), offer) for word in words]
    spans = [span for each in found for span in each] if all(found) else []
    head = _RE_NAME_VERSION.sub("", name).strip()
    if " " in head:
        spans.extend(_spans(license_id, _word_pattern(head), offer))
    return spans


def version_of(words: str) -> str | None:
    """The first version in *words* ("2.0" of "GPL-2.0"), or None."""
    found = _RE_ID_VERSION.search(words)
    return found.group() if found else None


def same_versions(one: str | None, other: str | None) -> bool:
    """Whether two versions are one ("2" and "2.0"; "2" and "2.1" too: a
    version stated as a major names each minor); any where either is None."""
    if one is None or other is None:
        return True
    return f"{one}.".startswith(f"{other}.") or f"{other}.".startswith(f"{one}.")


def gnu_family(words: str) -> str:
    """The GNU family *words* name ("LGPL", "AGPL", "GPL"), or ``""``."""
    if not _RE_GNU_WORDS.search(words):
        return ""
    if _RE_LESSER.search(words):
        return "LGPL"
    return "AGPL" if _RE_AFFERO.search(words) else "GPL"


def gnu_names(offer: str) -> list[tuple[int, int, str, str | None]]:
    """Each GNU name in *offer* (its marks one space): its span, its family
    (:func:`gnu_family`) and the version after it, if any."""
    return [
        (*m.span(), gnu_family(m.group()), m.group(1))
        for m in _RE_GNU_NAME.finditer(offer)
    ]


class _Names:
    """Where the names of an offer were read, for a lookup per word that
    costs no scan of every span or part."""

    def __init__(self, offer: str, spans: list[tuple[int, int]]) -> None:
        self._parts = [m.start() for m in _RE_PART.finditer(offer)]
        self._end = len(offer)
        self._starts = sorted(start for start, _ in spans)
        merged: list[list[int]] = []
        for start, end in sorted(spans):
            if merged and start <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], end)
            else:
                merged.append([start, end])
        self._heads = [start for start, _ in merged]
        self._tails = [end for _, end in merged]

    def covers(self, at: int) -> bool:
        """Whether *at* is inside a name read."""
        index = bisect.bisect_right(self._heads, at) - 1
        return index >= 0 and at < self._tails[index]

    def beside(self, at: int) -> bool:
        """Whether the word at *at* is one of a name read: no "or", "and",
        comma or ";" between them."""
        index = bisect.bisect_left(self._parts, at)
        start = self._parts[index - 1] if index else 0
        stop = self._parts[index] if index < len(self._parts) else self._end
        first = bisect.bisect_left(self._starts, start)
        return first < len(self._starts) and self._starts[first] < stop


def leftover(offer: str, spans: list[tuple[int, int]], versions: set[str]) -> list[str]:
    """The words of *offer* outside the names at *spans* that are no word
    of :data:`FILLER`, no qualifier of a name beside them ("the OpenIB.org
    BSD license") and no version of one of *versions* ("2" of a GPL-2.0
    offered; "3" of "version 2 or 3" is left)."""
    left: list[str] = []
    names = _Names(offer, spans)
    for match in _RE_WORD.finditer(offer):
        if names.covers(match.start()):
            continue
        word = match.group().rstrip(".+-'").lower()
        number = _RE_NUMBER.fullmatch(word)
        if number:
            if not any(same_versions(number.group(1), v) for v in versions):
                left.append(word)
        elif word in _QUALIFIERS:
            if not names.beside(match.start()):
                left.append(word)
        elif word not in FILLER:
            left.append(word)
    return left


def spaced(offer: str) -> str:
    """*offer* with each web address left out, a "/" between two words read
    as "or" ("BSD/GPLv2"), and each run of white space and comment marks
    one space."""
    return _RE_SPACES.sub(" ", _RE_SLASH.sub(" or ", _RE_URL.sub(" ", offer)))
