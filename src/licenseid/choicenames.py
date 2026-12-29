# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The licences the offer of a stated choice names (roadmap item 91).

Evidence only, read as a closed list: where an offer
(``choiceoffer.offer_of``) names a licence the input holds whole, by each
word of its ID ("MIT", "BSD", "CC0", "OpenIB") or by its List name up to its
version ("Mozilla Public License"), each a whole word and of the same
version where it states one ("GPLv2" is no GPL-3.0, "the 2-clause BSD
license" no BSD-3-Clause); each GNU name in it (:func:`gnu_names`: "the
GNU General Public License", "GPLv2"); and the words left
(:func:`leftover`): each one not of :data:`SLOT_WORDS` and no version of a
licence offered is a licence or a condition the reader does not know.
"""

import bisect
import re
from functools import lru_cache
from typing import Final, NamedTuple

__all__ = [
    "SLOT_WORDS",
    "Named",
    "gnu_family",
    "gnu_names",
    "gnu_stems",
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

#: The words a name of an offer's list may hold beside the name of its
#: licence ("the MIT license", "the Apache License, Version 2.0", "the BSD
#: license below", "GPL version 2 or any later version"): a slot of a fixed
#: shape (``choiceoffer``), never a word of a condition or of another work.
SLOT_WORDS: Final = frozenset(
    {
        "below", "clause", "following", "licence", "licences", "license",
        "licenses", "of", "only", "or", "the", "v", "version",
    }
)  # fmt: skip

# The words that qualify a BSD name right after them, never one alone, each
# with the clauses of the text it names ("the new BSD license" is
# BSD-3-Clause, "the simplified BSD license" BSD-2-Clause). "OpenIB.org"
# qualifies "BSD" after it, and "BSD" "OpenIB.org" before it ("the
# OpenIB.org BSD license" names Linux-OpenIB).
_BSD_QUALIFIERS: Final = {
    "modified": "3",
    "new": "3",
    "revised": "3",
    "simplified": "2",
}

# The words a slot holds only beside certain words (:func:`_qualifier_left`).
_QUALIFYING: Final = frozenset({"any", "bsd", "openib.org", *_BSD_QUALIFIERS})

# The word right before a place.
_RE_LAST_WORD: Final = re.compile(r"([A-Za-z0-9][A-Za-z0-9.+'-]*) $", re.ASCII)

# What parts the names of an offer's list: "or", "and", a comma, ";", and
# the "|" between its clauses.
_RE_PART: Final = re.compile(r"\b(?:or|and)\b|[,;|]", re.IGNORECASE | re.ASCII)

# A word of an offer's list: a run from a letter or digit, its end marks off.
# A word in any script: one of Cyrillic or Han is a word too, never read.
_RE_WORD: Final = re.compile(r"[^\W_][\w.+'-]*")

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
# after it is a word of SLOT_WORDS), with the version after it.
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

# A form glued to the version of an ID ("GPL-2.0-or-later", "GPLv2-only"):
# read as words ("GPL-2.0 or later"), as the grant readers read them.
_RE_GLUED_FORM: Final = re.compile(
    r"(?<=\d)-(or-later|only)\b", re.IGNORECASE | re.ASCII
)


def is_gnu(license_id: str) -> bool:
    """Whether *license_id* is a GNU licence: GPL, LGPL or AGPL."""
    return re.match(r"(?:A|L)?GPL-\d", license_id, re.IGNORECASE | re.ASCII) is not None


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
    return same_versions(stated, own.group())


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


def _parts(version: str) -> list[str]:
    """The numbers of *version*, its trailing zeros off ("2.0" is "2")."""
    parts = version.split(".")
    while len(parts) > 1 and parts[-1].strip("0") == "":
        parts.pop()
    return parts


def same_versions(stated: str | None, own: str | None) -> bool:
    """Whether the version *stated* names the licence of version *own*:
    "2" and "2.0" are one, "2" names "2.1" too (a major alone names each
    minor), "2.0" names no "2.1" and "2.0.1" no "2.0"; any where either is
    None."""
    if stated is None or own is None:
        return True
    if "." not in stated:
        return own.split(".", 1)[0] == stated
    return _parts(stated) == _parts(own)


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


# The versions of each GNU licence on the List.
_GNU_VERSIONS: Final = {
    "GPL": ("1.0", "2.0", "3.0"),
    "LGPL": ("2.0", "2.1", "3.0"),
    "AGPL": ("1.0", "3.0"),
}

# A grant of later versions right after a version.
_RE_LATER: Final = re.compile(
    r"\+|[ ,(-]*or (?:\(at your option\) )?(?:any )?later\b", re.IGNORECASE | re.ASCII
)


def gnu_stems(offer: str) -> list[str]:
    """Each GNU licence *offer* names with a version of the List ("GPL-2.0"
    of "GPLv2" or "GPL Version 2"), once, in order. One named with no
    version ("the MIT and GPL licenses") is none, and so is "LGPLv2", 2.0 or
    2.1, but with later versions ("LGPLv2+")."""
    stems = [
        f"{family}-{own}"
        for _, end, family, version in gnu_names(offer)
        for own in _GNU_VERSIONS[family]
        if version is not None
        and _parts(version) == _parts(own)
        and ((family, version) != ("LGPL", "2") or _RE_LATER.match(offer, end))
    ]
    return list(dict.fromkeys(stems))


class Named(NamedTuple):
    """A name read in an offer: where it starts and ends, the version of
    its licence (empty for none), whether that is a GNU one, and the
    licence it names (a GNU one by its family: "GNU:GPL")."""

    start: int
    end: int
    version: str
    gnu: bool = False
    owner: str = ""


class _Names:
    """Where the names of an offer were read, for a lookup per word that
    costs no scan of every name or part."""

    def __init__(self, offer: str, names: list[Named]) -> None:
        self._parts = [m.start() for m in _RE_PART.finditer(offer)]
        self._bars = [at for at, char in enumerate(offer) if char == "|"]
        self._end = len(offer)
        self._by_start = sorted(names)
        self._starts = [name.start for name in self._by_start]
        self._by_end = sorted(names, key=lambda name: name.end)
        self._ends = [name.end for name in self._by_end]
        merged: list[list[int]] = []
        for name in self._by_start:
            if merged and name.start <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], name.end)
            else:
                merged.append([name.start, name.end])
        self._heads = [start for start, _ in merged]
        self._tails = [end for _, end in merged]

    def tail(self, at: int) -> int | None:
        """The end of the name read *at* is inside, or None."""
        index = bisect.bisect_right(self._heads, at) - 1
        return self._tails[index] if index >= 0 and at < self._tails[index] else None

    @staticmethod
    def _between(marks: list[int], at: int, end: int) -> tuple[int, int]:
        """Where the run between two of the sorted *marks* that holds *at*
        starts and ends (*end* past the last)."""
        index = bisect.bisect_left(marks, at)
        start = marks[index - 1] if index else 0
        stop = marks[index] if index < len(marks) else end
        return start, stop

    def beside(self, at: int) -> bool:
        """Whether the word at *at* is one of a name read: no "or", "and",
        comma, ";" or "|" between them."""
        start, stop = self._between(self._parts, at, self._end)
        first = bisect.bisect_left(self._starts, start)
        return first < len(self._starts) and self._starts[first] < stop

    def version_near(self, start: int, end: int) -> str:
        """The version of the licence whose name is nearest the word at
        *start* to *end*, in its part where one is ("2" of "the GPL as
        published by the FSF, version 2 | the BSD license"; "3" of
        "3-clause BSD"), else in the list ("3" of "GPL version 2 or 3");
        before it on a tie; empty for none."""
        low, high = self._between(self._parts, start, self._end)
        near = self._nearest(start, end, low, high) or self._nearest(
            start, end, 0, self._end
        )
        return near.version if near else ""

    def gnu_near(self, start: int, end: int) -> bool:
        """Whether the name nearest the word at *start* to *end* in its
        clause (between two "|") is a GNU one: "or later" of "the GPL
        version 2 or later", never of "the Apache License 2.0 or later"."""
        low, high = self._between(self._bars, start, self._end)
        near = self._nearest(start, end, low, high)
        return bool(near and near.gnu)

    def _nearest(self, start: int, end: int, low: int, high: int) -> Named | None:
        """The name read from *low* to *high* nearest *start* to *end*,
        the one before it on a tie."""
        before = bisect.bisect_right(self._ends, start) - 1
        after = bisect.bisect_left(self._starts, end)
        gaps: list[tuple[int, int, Named]] = []
        if before >= 0 and self._by_end[before].start >= low:
            gaps.append((start - self._ends[before], 0, self._by_end[before]))
        if after < len(self._starts) and self._starts[after] < high:
            gaps.append((self._starts[after] - end, 1, self._by_start[after]))
        return min(gaps)[2] if gaps else None


def _qualifier_left(word: str, at: int, offer: str, names: _Names) -> bool:
    """Whether the qualifier *word* at *at* of *offer* is left: "any" not
    of "any later version", a BSD qualifier not of a BSD text of its
    clauses, "OpenIB.org" and "BSD" not of each other."""
    after = _RE_WORD.match(offer, at + len(word) + 1)
    following = after.group().lower() if after else ""
    if word == "any":
        return following != "later"
    if word == "openib.org":
        return not (following == "bsd" and names.beside(at))
    if word == "bsd":
        before = _RE_LAST_WORD.search(offer, max(0, at - 40), at)
        return not (before and before.group(1).lower() == "openib.org")
    clauses = _BSD_QUALIFIERS[word]
    return not (
        following == "bsd" and names.version_near(at, at + len(word)) == clauses
    )


def _left(word: str, at: int, offer: str, names: _Names) -> bool:
    """Whether *word* (lower case, its end marks off) at *at* of *offer* is
    a word no slot of a name holds."""
    number = _RE_NUMBER.fullmatch(word)
    if number:
        version = names.version_near(at, at + len(word))
        return not (version and same_versions(number.group(1), version))
    if word == "later":
        return not names.gnu_near(at, at + len(word))
    if word in _QUALIFYING:
        return _qualifier_left(word, at, offer, names)
    return word not in SLOT_WORDS


def leftover(offer: str, spans: list[Named]) -> list[str]:
    """The words of *offer* outside the names at *spans* that are no word
    of :data:`SLOT_WORDS`, no "later" of a GNU name (:meth:`_Names.gnu_near`),
    no qualifier of a name beside them ("the OpenIB.org BSD license", "the
    new BSD license") and no
    version of the licence whose name is nearest ("2" of a GPL-2.0
    offered; "3" of "GPL version 2 or 3" is left). What a "-" glues to the
    end of a name is judged as a word of its own
    ("Apache-2.0-with-LLVM-exception" leaves "with-llvm-exception")."""
    left: list[str] = []
    names = _Names(offer, spans)
    for match in _RE_WORD.finditer(offer):
        start, end = match.span()
        tail = names.tail(start)
        if tail is not None:
            rest = _RE_WORD.search(offer, tail, end) if tail < end else None
            if rest is None or offer[tail] != "-":
                continue  # "GPL-2.0+", "MIT's", "OpenIB.org"
            start = rest.start()
        word = offer[start:end].rstrip(".+-'").lower()
        if _left(word, start, offer, names):
            left.append(word)
    return left


def spaced(offer: str) -> str:
    """*offer* with each web address left out, a "/" between two words read
    as "or" ("BSD/GPLv2"), a form glued to a version as words
    ("GPL-2.0-or-later" as "GPL-2.0 or later"), and each run of white space
    and comment marks one space."""
    offer = _RE_SLASH.sub(" or ", _RE_URL.sub(" ", offer))
    offer = _RE_GLUED_FORM.sub(lambda m: " " + m.group(1).replace("-", " "), offer)
    return _RE_SPACES.sub(" ", offer)
