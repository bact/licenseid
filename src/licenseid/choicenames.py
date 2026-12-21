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
from collections.abc import Callable
from functools import lru_cache
from typing import Final

__all__ = [
    "gnu_family",
    "is_gnu",
    "mention_key",
    "mentions",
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

# The version in a mention: "2.0" of "GPL-2.0", "2" of "GPLv2".
_RE_MENTION_VERSION: Final = re.compile(
    r"(?:(?<![A-Za-z0-9])|(?<=[vV]))\d+(?:\.\d+)*", re.ASCII
)

# A version written before a name: "the 2-clause BSD license", "version 3
# of the GPL".
_RE_VERSION_BEFORE: Final = re.compile(
    r"(?:\b(\d+(?:\.\d+)*)[- ]clause|\bv(?:ersion)?\.? ?(\d+(?:\.\d+)*) of"
    r"(?: the)?) $",
    re.IGNORECASE | re.ASCII,
)

# A word that may be an ID ("ISC", "Apache-2.0", "CC0-1.0"): a mention where
# the List has it. It starts after no mark of a word, so "a.a.a" is tried once.
_RE_TOKEN: Final = re.compile(r"(?<![\w.+-])[A-Za-z0-9][A-Za-z0-9.+-]*", re.ASCII)

# Each other mention of a licence: "GPLv2", a GNU acronym ("GPL", "LGPL"),
# a family no ID names alone ("BSD", "CC0", "public domain"), or a word or
# capitalised words before "License" ("MIT License", "zlib license", "GNU
# General Public License").
_RE_MENTION: Final = re.compile(
    r"(?<![\w.+-])[A-Za-z]+v\d[\w.]*"
    r"|\b(?:A|L)?GPL\b|\b(?:BSD|CC0)\b|\bpublic domain\b"
    r"|(?<![\w.+-])[A-Z][\w.+-]*(?:[ \t]+[A-Z][\w.+-]*){0,4}[ \t]+[Ll]icen[cs]e\b"
    r"|(?<![\w.+-])[a-z][\w.+-]*[ \t]+licen[cs]e\b",
    re.ASCII,
)

# The words of a capitalised run that name no licence ("This Software
# License", "The Following License").
_GENERIC: Final = frozenset(
    {
        "a", "above", "an", "any", "below", "both", "clause", "contributor",
        "different", "dual", "each", "either", "following", "free", "its",
        "license", "licence", "new", "one", "open", "or", "original", "other",
        "our", "same", "separate", "software", "source", "that", "the",
        "their", "these", "this", "those", "two", "under", "your",
    }
)  # fmt: skip

# The family of a mention of a GNU licence: LGPL, AGPL, else GPL.
_RE_GNU_WORDS: Final = re.compile(
    r"\b(?:GNU|(?:A|L)?GPL|General\s+Public)", re.IGNORECASE | re.ASCII
)
_RE_LESSER: Final = re.compile(r"\b(?:LGPL|Lesser|Library)", re.IGNORECASE | re.ASCII)
_RE_AFFERO: Final = re.compile(r"\b(?:AGPL|Affero)", re.IGNORECASE | re.ASCII)

# A web address: no licence is named in one ("apache.org/licenses/LICENSE-2.0").
_RE_URL: Final = re.compile(
    r"\b(?:https?|ftp)://\S*|\bwww\.\S*", re.IGNORECASE | re.ASCII
)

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
    """The first version in *words* ("2.0" of "GPL-2.0", "2" of "GPLv2"),
    or None."""
    found = _RE_MENTION_VERSION.search(words)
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


def mentions(offer: str, listed: Callable[[str], bool]) -> list[tuple[int, int]]:
    """The span of each mention of a licence in *offer* (its marks one
    space): a word the List has as an ID (*listed*: "ISC", "Apache-2.0"),
    or one of :data:`_RE_MENTION` not all generic words."""
    found = [
        m.span() for m in _RE_TOKEN.finditer(offer) if listed(m.group().rstrip(".+-"))
    ]
    for match in _RE_MENTION.finditer(offer):
        if not {w.lower() for w in match.group().split()} <= _GENERIC:
            found.append(match.span())
    return found


def mention_key(words: str, listed: Callable[[str], bool]) -> str:
    """Which licence a mention is, so two mentions of one count once: its
    GNU family, else the first ID the List has in it ("NCSA" of "Illinois
    NCSA Open Source License"), else its first word; up to a dash
    ("Apache-2.0" and "Apache License" are "apache")."""
    family = gnu_family(words)
    if family:
        return family
    ids = (m.group().rstrip(".+-") for m in _RE_TOKEN.finditer(words))
    first = next((word for word in ids if listed(word)), None)
    return (first or words.split()[0]).split("-")[0].lower()


def spaced(offer: str) -> str:
    """*offer* with each web address left out and each run of white space
    and comment marks one space."""
    return _RE_SPACES.sub(" ", _RE_URL.sub(" ", offer))
