# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Licence families by name and steward (roadmap items 79 and 87).

A package often states a family (``License :: OSI Approved :: BSD License``)
where its licence file names one member (``BSD-3-Clause``). :func:`family_of`
names the families of a licence and :func:`in_family` asks whether a licence
is in one, so that no caller keeps a family table of its own. Whether a pair
is a narrowing or a conflict is the caller's to judge. A family says nothing
about obligations (``0BSD``, in ``BSD License``, asks for no attribution).

A family is named by a classifier of :data:`licenseid.trovenames.TROVE_NAMES`,
or, where no classifier names it, by the prefix its members' List names share
(``Creative Commons``); never by a name of ours. Where
:data:`licenseid.familyrows.FAMILIES` has a row, the row is the family;
otherwise a classifier that reads as a licence (``stated`` or ``assumed``) is
the family of that licence alone, and any other (a category such as ``OSI
Approved``, a licence with no SPDX ID) has no members. A licence is read as
its stem (:func:`licenseid.plusoperator.grant_stem`): ``GPL-2.0-only``,
``GPL-2.0-or-later`` and ``GPL-2.0+`` are all ``GPL-2.0``, but a GNU
licence that states no "or later" (its ``-only`` form, or the bare deprecated
ID, which stands for both its twins) is in no classifier that grants "or
later". Only a GNU licence has an
``-only`` or ``-or-later`` form on the List, so ``MIT-only`` is in no family;
``MIT+`` is ``MIT`` or later, in ``MIT``'s. A licence ``WITH`` an exception is
read as its licence part. Standard library only, no database: a member is the
stem of an SPDX ID, as the List writes it."""

import functools
import re
from typing import Final, NamedTuple

from licenseid.exprtokens import PLAIN_SPACES
from licenseid.familyrows import FAMILIES, GFDL, TEXT_VARIANTS, WITH_EXCEPTION
from licenseid.listlookup import fold_case
from licenseid.plusoperator import (
    grant_stem,
    plus_after_qualifier,
    strip_plus_operator,
)
from licenseid.trovenames import TROVE_NAMES, strip_trove_path

# A stem of the GNU invariants forms: the List has only its "-only" and
# "-or-later" IDs, never the stem alone.
_NO_BARE: Final = frozenset(fold_case(m) for m in GFDL if "invariants" in m)
# The characters of one SPDX ID or ``LicenseRef-`` with its "+": a bracket,
# a ":" (``DocumentRef-``), a "/" or white space is no one licence.
_RE_ONE_ID: Final = re.compile(r"[A-Za-z0-9.+-]+")
# A licence WITH one exception: the licence part is read. The exception is
# an ``AdditionRef-`` or an ID shaped as one (``389-exception`` starts with
# a digit; an operator word is none), not checked against the List (any
# exception leaves the licence part). Read after ``PLAIN_SPACES``, so
# white space is a space; the parts are disjoint from the gap, so the match
# is linear.
_RE_WITH: Final = re.compile(
    r"(\S+) +WITH +(?:(?i:(?:DocumentRef-[A-Za-z0-9.-]+:)?AdditionRef-)[A-Za-z0-9.-]+"
    r"|(?!(?i:LicenseRef|DocumentRef|AdditionRef)-|(?:AND|OR|WITH)$)"
    r"[A-Za-z0-9][A-Za-z0-9.-]*)",
    re.ASCII,
)
# A variant of a licence (``TEXT_VARIANTS``), folded, to its licence.
_TEXT_VARIANTS: Final = {fold_case(k): v for k, v in TEXT_VARIANTS.items()}
# The licences whose IDs take "-only" and "-or-later" on the List.
_RE_GRANTED: Final = re.compile(r"(?:A|L)?GPL-|GFDL-", re.ASCII | re.IGNORECASE)


def members(family: str) -> tuple[str, ...]:
    """The stems of the licences in *family*, a family name: those of its row
    in :data:`licenseid.familyrows.FAMILIES`, else the stem of the one licence
    its classifier reads as; empty for a classifier with neither or a name
    that is no family."""
    row = FAMILIES.get(family)
    if row is not None:
        return row.members
    entry = TROVE_NAMES.get(family)
    if entry is None:
        return ()
    return tuple(dict.fromkeys(grant_stem(spdx_id) for spdx_id in entry.ids))


def _or_later(family: str) -> bool:
    """Whether *family* is a classifier that grants "or later" in its name."""
    return " or later" in family


def _rank(name: str) -> tuple[int, str]:
    """The order of the families of a licence: a row that is no line of
    versions first (the generic family), then a line of versions, then the
    classifier of one licence; by name within each."""
    row = FAMILIES.get(name)
    if row is None:
        return 2, name
    return int(row.line), name


@functools.cache
def _families() -> dict[str, tuple[str, ...]]:
    """Folded stem to the names of its families, generic first."""
    found: dict[str, list[str]] = {}
    for name in sorted(TROVE_NAMES.keys() | FAMILIES.keys(), key=_rank):
        for stem in members(name):
            found.setdefault(fold_case(stem), []).append(name)
    return {stem: tuple(names) for stem, names in found.items()}


class _Read(NamedTuple):
    """One licence as the families read it."""

    stem: str  # folded; empty for a form no List ID takes
    no_grant: bool  # states no "or later" (only a GNU classifier grants it)


def _read(licence: str) -> _Read | None:
    """*licence* read as one licence, else ``None``. A form no List ID takes
    (``MIT-only``, ``GPL-2.0-only+``) has an empty stem: no family."""
    value = licence.strip()
    with_exception = _RE_WITH.fullmatch(value.translate(PLAIN_SPACES))
    if with_exception:
        value = with_exception.group(1)
    if not _RE_ONE_ID.fullmatch(value):
        return None
    bare = strip_plus_operator(value)
    licence_part = WITH_EXCEPTION.get(fold_case(bare))
    if licence_part is None:
        return _stem_read(value, bare)
    if with_exception:  # a second exception: an expression not read
        return None
    # Its exception ends it: no "+" after it. A bare deprecated ID, it
    # states no "or later".
    return _Read(fold_case(licence_part) if bare == value else "", True)


def _stem_read(value: str, bare: str) -> _Read:
    """*value*, one ID, and *bare*, the same without its "+", read as its
    stem; an empty stem for a form no List ID takes."""
    if plus_after_qualifier(value):
        return _Read("", False)
    stem = grant_stem(bare)
    if stem != bare and not _RE_GRANTED.match(stem):
        return _Read("", False)
    if stem == bare and fold_case(stem) in _NO_BARE:
        return _Read("", False)
    granted = value != bare or fold_case(bare).endswith("-or-later")
    return _Read(fold_case(stem), not granted)


def _holding(read: _Read) -> tuple[str, ...]:
    """The families that hold *read*: a GNU licence that states no "or later"
    is in no "or later" classifier (whether it narrows one waits for ``relation()``)."""
    names = _families().get(read.stem, ())
    if read.no_grant:
        return tuple(name for name in names if not _or_later(name))
    return names


def family_of(licence: str) -> tuple[str, ...] | None:
    """The families of one licence, by name.

    ``family_of("BSD-3-Clause")`` is ``("BSD License",)``. A licence has as
    many families as rows and classifiers that hold it: ``GPL-3.0-only`` is
    in ``GNU General Public License (GPL)`` and ``GNU General Public License
    v3 (GPLv3)``; ``GPL-3.0-or-later`` also in the ``v2 or later`` and ``v3
    or later`` ones; ``CC0-1.0`` in ``Creative Commons`` and its own
    classifier. Its ``+`` form, and the ``-only`` and ``-or-later`` forms of
    a GNU licence, are read as the licence, but a GNU licence that states no
    "or later" (``GPL-2.0-only``, or the bare deprecated ``GPL-2.0``, which
    stands for both its twins) is in no "or later" classifier. A licence
    ``WITH`` one exception (``GPL-2.0-only WITH Classpath-exception-2.0``),
    and a deprecated ID with an exception
    (``GPL-2.0-with-classpath-exception``), are read as the licence. White
    space round the value is left off; an ID is matched in ASCII case
    folded, ``WITH`` only in upper case.

    Args:
        licence: One SPDX ID, as a declared value gives it, or one ID
            ``WITH`` one exception.

    Returns:
        The family names, the generic family first (a name with no version,
        then a line of versions, then the classifier of one licence), by name
        within each; empty for a licence in no family (an unknown ID,
        ``LicenseRef-``, a form no ID takes such as ``MIT-only``); ``None``
        for anything else: an ``AND`` or ``OR`` expression, brackets, a
        ``/``, a ``LicenseRef-`` or malformed exception, a lower-case
        ``with``, any other character, or an empty value.
    """
    read = _read(licence)
    return None if read is None else _holding(read)


def in_family(licence: str, family: str) -> bool | None:
    """Whether one licence is in *family*.

    Args:
        licence: One SPDX ID, as :func:`family_of` takes it.
        family: A family name (``BSD License``, ``Creative Commons``) or a
            whole ``License ::`` classifier, in its exact case; spaces and
            tabs round it are left off.

    Returns:
        Whether it is; ``None`` for a name that is no family (in another
        case, or a path in the wrong form) or one with no members
        (``OSI Approved``, ``Public Domain``), for a licence
        :func:`family_of` gives ``None`` for, and for a GNU licence that
        states no "or later" against an "or later" classifier of its line
        (``GPL-2.0-only`` or ``GPL-2.0`` and
        ``GNU General Public License v2 or later (GPLv2+)``), or for a
        variant the List gives a licence's text and page against a family
        of that licence
        (``MPL-2.0-no-copyleft-exception`` and ``Mozilla Public License
        2.0 (MPL 2.0)``, ``familyrows.TEXT_VARIANTS``): the caller judges
        that pair.
    """
    name = strip_trove_path(family) or family.strip(" \t")
    if not members(name):
        return None
    read = _read(licence)
    if read is None:
        return None
    if name in _holding(read):
        return True
    if read.no_grant and name in _families().get(read.stem, ()):
        return None
    base = _TEXT_VARIANTS.get(read.stem)
    if base is not None and base in members(name):
        return None
    return False
