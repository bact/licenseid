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

Standard library, ``classify`` (the one "or later" reader), ``gplheaders``
(where a sentence ends) and ``normalize`` only.
"""

import re
from typing import Final

from licenseid.classify import OR_LATER_PHRASE
from licenseid.gplheaders import SENTENCE_END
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
#: Dashes, which may stand on either side of a joining word ("version 2 -
#: or the MIT License").
_DASHES = ("-", "\u2013", "\u2014")
#: The words that join two licences: a choice or a list. Not ",": "the GNU
#: GPL, version 2" is one licence.
_JOINS: Final = frozenset({"or", "and", "&", "/", "alternatively"})
#: The words that may stand between a joining word and the name before it:
#: the rest of a licence's name and its version ("MIT License, version 2.0
#: or").
_NAME_TAIL: Final = frozenset(
    {
        "license",
        "licence",
        "licenses",
        "licences",
        "version",
        "v",
        *_SHARED_WORDS,
        *_DASHES,
    }
)
#: Who chooses, in "at your option" ("at the user's option").
_CHOOSERS: Final = frozenset(
    {"your", "their", "user's", "users", "licensee's", "recipient's"}
)
#: What is chosen ("at your discretion").
_CHOSEN: Final = frozenset({"option", "choice", "discretion"})
#: The words that may stand between a joining word and the name after it
#: ("and the GPL", "and under the terms of the GPL"); "terms of" only after
#: "under" or a choice: "MIT License and terms of the GPL" lists no licence.
#: After a choice also its wording ("or, at your option, the MIT License",
#: "or, if you prefer, the GPL").
_ARTICLES: Final = frozenset({"a", "an", "the", "under", *_DASHES})
_TERMS_OF: Final = frozenset({"terms", "of"})
_CHOICE_WORDS: Final = (
    _ARTICLES
    | _TERMS_OF
    | {
        "at",
        "own",
        *_CHOOSERS,
        *_CHOSEN,
        "if",
        "you",
        "prefer",
        "like",
        "wish",
        "else",
        "optionally",
        "alternatively",
    }
)
_CHOICES: Final = frozenset({"or", "alternatively"})
#: The wordings of a choice, but "at ... option", that join two licences
#: with no joining word ("MIT License, if you prefer GPL version 2").
#: "Optionally", "if you wish" and "if you like" are none: "MIT License,
#: optionally GPL plugins" lists a part.
_PREFER: Final = (("if", "you", "prefer"),)
#: A version number ("2", "v2.1", "2.0+").
_VERSION: Final = re.compile(r"(?a:v?\d+(?:\.\d+)*\+?)", re.IGNORECASE)
#: A word, or a "/" or "&" that stands as one.
_WORD: Final = re.compile(r"[/&]|[^\s/&,;()\[\]]+")
#: Where a sentence ends, as the notice reader reads one (``gplheaders``):
#: not ";" ("version 2; or, at your option, the MIT License"), and a join
#: must touch both names anyway.
_SENTENCE_END: Final = re.compile(SENTENCE_END)
#: "and/or", one joining word ("or").
_AND_OR: Final = re.compile(r"\b(?a:and)/(?a:or)\b", re.IGNORECASE)
#: The word after a GNU short name that makes it no licence of the input
#: ("Apache License 2.0 and GPLv3 compatible").
_COMPATIBLE: Final = ("compatib", "incompatib")
_ASCII_LOWER: Final = str.maketrans(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"
)

#: The function words of a name ("The Unlicense"): no evidence either.
_FUNCTION: Final = frozenset({"a", "an", "and", "of", "or", "the", "to"})
#: The letters a GNU licence's ID starts with.
_GNU_IDS: Final = ("gpl", "lgpl", "agpl")


def joins_a_gnu_licence(raw: str, license_id: str, name: frozenset[str]) -> bool:
    """Whether a sentence of *raw* joins the hit to a GNU licence by "or",
    "and", "&", "/" or the wording of a choice ("at your option"): a word of
    the hit's *name* and a GNU licence (its short name, or "GNU" and a word
    of its name), the joining word between them. An "or later" grant is
    read off first: its "or" joins nothing. A hit that is a GNU licence
    itself, its name a mention too, is joined to a second GNU licence
    (``GNU Lesser General Public License v2.1 or GNU General Public License
    v2``)."""
    gnu_hit = _fold(license_id).startswith(_GNU_IDS)
    # "GNU" of a GNU hit's own name is read as a mention ("GNU readline" is
    # none).
    named = name - _FUNCTION - _SHARED - {"license", "licence", "gnu"}
    raw = _AND_OR.sub("or", OR_LATER_PHRASE.sub(_digit_left, raw))
    for sentence in _SENTENCE_END.split(raw):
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
        if (_SHORT_NAME.fullmatch(word) and not _compatible(words, i))
        or (
            _fold(word) == "gnu"
            and i + 1 < len(words)
            and _fold(words[i + 1]) in _AFTER_GNU
            and not _compatible(words, i + 1)
        )
    ]


def _compatible(words: list[str], i: int) -> bool:
    """Whether the name at *i* only says what the input works with ("GPL
    compatible", "GPL v3 compatible", "GNU GPL compatible"): a version may
    stand between."""
    after = i + 1
    if after < len(words) and _VERSION.fullmatch(words[after]):
        after += 1
    return after < len(words) and _fold(words[after]).startswith(_COMPATIBLE)


def _fold(word: str) -> str:
    """*word* in lower case, ASCII letters only: keywords match in ASCII
    case (the Kelvin sign is no "k")."""
    return word.translate(_ASCII_LOWER)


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
        option = _option(words, join)
        if _fold(word) not in _JOINS and not option:
            continue
        before = _name_before(words, join)
        after = _name_after(words, join + option - 1 if option else join)
        if (before in mine and after in gnu) or (before in gnu and after in mine):
            return True
    return False


def _option(words: list[str], at: int) -> int:
    """The number of words of a choice's wording at *at* ("at your option",
    "at the user's own choice", "if you prefer"), which stands for a joining
    word; 0 where none starts there. After a joining word ("or, at your
    option") the name before is that word: no second join."""
    # A typographic apostrophe is an apostrophe ("user\u2019s").
    folded = [_fold(w).replace("\u2019", "'") for w in words[at : at + 5]]
    for prefer in _PREFER:
        if tuple(folded[: len(prefer)]) == prefer:
            return len(prefer)
    if folded[:1] != ["at"]:
        return 0
    i = 2 if folded[1:2] == ["the"] else 1
    if folded[i : i + 1] and folded[i] in _CHOOSERS:
        i += 2 if folded[i + 1 : i + 2] == ["own"] else 1
        if folded[i : i + 1] and folded[i] in _CHOSEN:
            return i + 1
    return 0


def _name_before(words: list[str], join: int) -> int:
    """The word that ends the name before *join*, past the rest of a name and
    its version; -1 where none does."""
    i = join - 1
    while i >= 0 and (
        _fold(words[i]) in _NAME_TAIL or _VERSION.fullmatch(words[i]) is not None
    ):
        i -= 1
    return i


def _name_after(words: list[str], join: int) -> int:
    """The word that starts the name after *join*, past an article (and a
    choice's wording after a choice)."""
    skipped = _CHOICE_WORDS if _fold(words[join]) in _CHOICES else _ARTICLES
    i = join + 1
    while i < len(words) and _fold(words[i]) in skipped:
        if _fold(words[i]) == "under":
            skipped = skipped | _TERMS_OF
        i += 1
    return i
