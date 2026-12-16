# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The rule of ``namerules`` that doubts a name hit joined to a GNU licence
(roadmap item 88): ``LGPL version 2.1 or the Mozilla Public License``, ``MIT
License or GNU General Public License version 2``. The hit is one half of a
choice or a list; a GNU short name ("GPL version 2") names no ID of the List,
so ``namerules.names_another_id`` does not see it, and a version written
otherwise than the List's name ("version 2", not "v2.0") hides a full name
from ``namehits``.

Standard library, ``classify`` (the one "or later" reader) and ``normalize``
only.
"""

import re
from typing import Final

from licenseid.classify import OR_LATER_PHRASE
from licenseid.normalize import normalize_text

#: A GNU licence by its short name, its version glued or not ("GPL",
#: "LGPLv2.1", "GPL-2.0+", "AGPL-3.0-only").
_SHORT_NAME: Final = re.compile(
    r"(?a:[al]?gpl)(?:[-_]?v?\d+(?:\.\d+)*)?(?:\+|-only|-or-later)?", re.IGNORECASE
)
#: The words after "GNU" that make it a licence's name, not a tool's ("GNU
#: make", "GNU/Linux").
_AFTER_GNU: Final = frozenset(
    {"general", "lesser", "library", "affero", "free", "gpl", "lgpl", "agpl"}
)
#: The words of a GNU licence's name that other names share ("Mozilla Public
#: License"): no evidence of the hit's own name.
_SHARED_WORDS = ("general", "public", "lesser", "library", "affero")
_SHARED: Final = frozenset(_SHARED_WORDS)
#: The words that join two licences: a choice or a list. Not ",": "the GNU
#: GPL, version 2" is one licence.
_JOINS: Final = frozenset({"or", "and", "&", "/", "alternatively"})
#: The words that may stand between a joining word and the name before it:
#: the rest of a licence's name and its version ("MIT License, version 2.0
#: or").
_NAME_TAIL: Final = frozenset(
    {"license", "licence", "licenses", "licences", "version", "v", *_SHARED_WORDS}
)
#: The words that may stand between a joining word and the name after it.
_ARTICLES: Final = frozenset({"a", "an", "the"})
#: A version number ("2", "v2.1", "2.0+").
_VERSION: Final = re.compile(r"(?a:v?\d+(?:\.\d+)*\+?)", re.IGNORECASE)
#: A word, or a "/" or "&" that stands as one.
_WORD: Final = re.compile(r"[/&]|[^\s/&,;()\[\]]+")
#: Where a sentence ends, as the notice reader reads one (``gplheaders``),
#: and ";".
_SENTENCE_END: Final = re.compile(r"[.!?;](?=\s|$)|\n[ \t\r*#/]*\n")

#: The function words of a name ("The Unlicense"): no evidence either.
_FUNCTION: Final = frozenset({"a", "an", "and", "of", "or", "the", "to"})
#: The letters a GNU licence's ID starts with.
_GNU_IDS: Final = ("gpl", "lgpl", "agpl")


def joins_a_gnu_licence(raw: str, license_id: str, name: frozenset[str]) -> bool:
    """Whether a sentence of *raw* joins the hit to a GNU licence by "or",
    "and", "&" or "/": a word of the hit's *name* and a GNU licence (its
    short name, or "GNU" and a word of its name), the joining word between
    them. An "or later" grant is read off first: its "or" joins nothing. A
    hit that is a GNU licence itself, its name a mention too, is joined to a
    second GNU licence (``GNU Lesser General Public License v2.1 or GNU
    General Public License v2``)."""
    gnu_hit = license_id.lower().startswith(_GNU_IDS)
    # "GNU" of a GNU hit's own name is read as a mention ("GNU readline" is
    # none).
    named = name - _FUNCTION - _SHARED - {"license", "licence", "gnu"}
    for sentence in _SENTENCE_END.split(OR_LATER_PHRASE.sub(_digit_left, raw)):
        words = [w.strip(".:\"'") for w in _WORD.findall(sentence)]
        gnu = _gnu_mentions(words)
        if not gnu:
            continue
        mine = _mentions(words, named)
        if gnu_hit:
            mine = sorted({*mine, *gnu})
        if mine and _joined(words, set(mine), set(gnu)):
            return True
    return False


def _digit_left(match: re.Match[str]) -> str:
    """The digit an "or later" phrase starts with ("v2.0 or later"), else a
    space: "v2." would end a sentence."""
    return match[0][0] if match[0][0].isdigit() else " "


def _gnu_mentions(words: list[str]) -> list[int]:
    """Where *words* name a GNU licence: its short name, or "GNU" before a
    word of its name."""
    return [
        i
        for i, word in enumerate(words)
        if _SHORT_NAME.fullmatch(word)
        or (
            word.lower() == "gnu"
            and i + 1 < len(words)
            and words[i + 1].lower() in _AFTER_GNU
        )
    ]


def _mentions(words: list[str], named: frozenset[str]) -> list[int]:
    """Where *words* hold a word of the hit's name."""
    return [
        i for i, word in enumerate(words) if named & set(normalize_text(word).split())
    ]


def _joined(words: list[str], mine: set[int], gnu: set[int]) -> bool:
    """Whether a joining word stands right between a word of *mine* and a GNU
    mention of *gnu* (two GNU mentions where *mine* holds *gnu*): only the
    rest of a name and its version before it, only an article after it. A
    join that touches one name alone joins it to nothing ("MIT License and
    is GPL compatible", "Apache License 2.0 / not GPL")."""
    for join, word in enumerate(words):
        if word.lower() not in _JOINS:
            continue
        before = _name_before(words, join)
        after = _name_after(words, join)
        if (before in mine and after in gnu) or (before in gnu and after in mine):
            return True
    return False


def _name_before(words: list[str], join: int) -> int:
    """The word that ends the name before *join*, past the rest of a name and
    its version; -1 where none does."""
    i = join - 1
    while i >= 0 and (
        words[i].lower() in _NAME_TAIL or _VERSION.fullmatch(words[i]) is not None
    ):
        i -= 1
    return i


def _name_after(words: list[str], join: int) -> int:
    """The word that starts the name after *join*, past an article."""
    i = join + 1
    while i < len(words) and words[i].lower() in _ARTICLES:
        i += 1
    return i
