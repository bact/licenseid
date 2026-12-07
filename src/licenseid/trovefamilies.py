# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Licence families, named by trove classifier (roadmap item 79).

A package often states a family (``License :: OSI Approved :: BSD License``)
where its licence file names one member (``BSD-3-Clause``): a narrowing, not
a conflict. :func:`family_of` names the families of a licence and
:func:`in_family` asks whether a licence is in one, so that no caller keeps a
family table of its own.

A family is named by a classifier of :data:`licenseid.trovenames.TROVE_NAMES`,
never by a name of ours. A classifier that reads as a licence (``stated`` or
``assumed``) is the family of that licence alone. A classifier that names no
one licence is a family only where :data:`FAMILY_MEMBERS` lists its members;
a category (``OSI Approved``) or a licence with no SPDX ID has none. A
licence is read as its stem (:func:`licenseid.plusoperator.grant_stem`):
``GPL-2.0-only``, ``GPL-2.0-or-later`` and ``GPL-2.0+`` are all ``GPL-2.0``.
Only a GNU licence has an ``-only`` or ``-or-later`` form on the List, so
``MIT-only`` is in no family; ``MIT+`` is ``MIT`` or later, in ``MIT``'s.
Standard library only, no database: the members are SPDX IDs as written.
"""

import functools
import re
from collections.abc import Mapping
from typing import Final

from licenseid.listlookup import fold_case
from licenseid.plusoperator import (
    grant_stem,
    plus_after_qualifier,
    strip_plus_operator,
)
from licenseid.trovenames import TROVE_NAMES, strip_trove_path

# fmt: off
_BSD: Final = (
    "BSD-1-Clause", "BSD-2-Clause", "BSD-2-Clause-Darwin",
    "BSD-2-Clause-FreeBSD", "BSD-2-Clause-NetBSD", "BSD-2-Clause-Patent",
    "BSD-2-Clause-Views", "BSD-2-Clause-first-lines",
    "BSD-2-Clause-pkgconf-disclaimer", "BSD-2-Clause-pos-unchanged",
    "BSD-3-Clause", "BSD-3-Clause-Attribution", "BSD-3-Clause-Clear",
    "BSD-3-Clause-HP", "BSD-3-Clause-LBNL", "BSD-3-Clause-Modification",
    "BSD-3-Clause-No-Military-License", "BSD-3-Clause-No-Nuclear-License",
    "BSD-3-Clause-No-Nuclear-License-2014", "BSD-3-Clause-No-Nuclear-Warranty",
    "BSD-3-Clause-Open-MPI", "BSD-3-Clause-OpenWebUI", "BSD-3-Clause-Sun",
    "BSD-3-Clause-Tso", "BSD-3-Clause-acpica", "BSD-3-Clause-flex",
    "BSD-4-Clause", "BSD-4-Clause-Shortened", "BSD-4-Clause-UC",
    "BSD-4.3RENO", "BSD-4.3TAHOE", "BSD-Advertising-Acknowledgement",
    "BSD-Attribution-HPND-disclaimer", "BSD-Inferno-Nettverk",
    "BSD-Mark-Modifications", "BSD-Source-Code",
    "BSD-Source-Code-no-disclaimer", "BSD-Source-beginning-file",
    "BSD-Systemics", "BSD-Systemics-W3Works", "BSD-ask-to-endorse",
)
_GFDL: Final = tuple(
    f"GFDL-1.{minor}{kind}"
    for minor in (1, 2, 3)
    for kind in ("", "-invariants", "-no-invariants")
)
# fmt: on
# A stem of the GNU invariants forms: the List has only its "-only" and
# "-or-later" IDs, never the stem alone.
_NO_BARE: Final = frozenset(fold_case(m) for m in _GFDL if "invariants" in m)
# The characters of one SPDX ID or ``LicenseRef-`` with its "+": a bracket,
# a ":" (``DocumentRef-``), a "/" or white space is no one licence.
_RE_ONE_ID: Final = re.compile(r"[A-Za-z0-9.+-]+")
# The licences whose IDs take "-only" and "-or-later" on the List.
_RE_GRANTED: Final = re.compile(r"(?:A|L)?GPL-|GFDL-", re.ASCII | re.IGNORECASE)

#: The members of each family that a classifier names without naming one
#: licence: key a classifier name of ``TROVE_NAMES`` read as ``none``, value
#: the stems of its members, as the SPDX License List writes them. A row is
#: added with its source in ``tools/lists_page/evidence.py``; what a row
#: leaves out, and why, is in ``FAMILY_NOTES`` there.
FAMILY_MEMBERS: Final[Mapping[str, tuple[str, ...]]] = {
    "Academic Free License (AFL)": (
        "AFL-1.1", "AFL-1.2", "AFL-2.0", "AFL-2.1", "AFL-3.0",
    ),
    "Apache Software License": ("Apache-1.0", "Apache-1.1", "Apache-2.0"),
    "Apple Public Source License": ("APSL-1.0", "APSL-1.1", "APSL-1.2", "APSL-2.0"),
    "Artistic License": (
        "Artistic-1.0", "Artistic-1.0-Perl", "Artistic-1.0-cl8", "Artistic-2.0",
        "Artistic-dist",
    ),
    "BSD License": _BSD,
    "Common Public License": ("CPL-1.0",),
    "Eiffel Forum License": ("EFL-1.0", "EFL-2.0"),
    "Eiffel Forum License (EFL)": ("EFL-1.0", "EFL-2.0"),
    "GNU Free Documentation License (FDL)": _GFDL,
    "GNU General Public License (GPL)": ("GPL-1.0", "GPL-2.0", "GPL-3.0"),
    "GNU Library or Lesser General Public License (LGPL)": (
        "LGPL-2.0", "LGPL-2.1", "LGPL-3.0",
    ),
    "IBM Public License": ("IPL-1.0",),
    "Netscape Public License (NPL)": ("NPL-1.0", "NPL-1.1"),
    "Python Software Foundation License": ("PSF-2.0",),
    "Sun Public License": ("SPL-1.0",),
    "W3C License": ("W3C", "W3C-19980720", "W3C-20150513"),
    "Zope Public License": ("ZPL-1.1", "ZPL-2.0", "ZPL-2.1"),
    "zlib/libpng License": ("Zlib", "zlib-acknowledgement"),
}  # fmt: skip


def members(family: str) -> tuple[str, ...]:
    """The stems of the licences in *family*, a classifier name: those of
    :data:`FAMILY_MEMBERS`, else the stem of the one licence it reads as;
    empty for a classifier with neither or a name that is no classifier."""
    listed = FAMILY_MEMBERS.get(family)
    if listed is not None:
        return listed
    entry = TROVE_NAMES.get(family)
    if entry is None:
        return ()
    return tuple(dict.fromkeys(grant_stem(spdx_id) for spdx_id in entry.ids))


@functools.cache
def _families() -> dict[str, tuple[str, ...]]:
    """Folded stem to the classifier names of its families, sorted."""
    found: dict[str, list[str]] = {}
    for name in sorted(TROVE_NAMES):
        for stem in members(name):
            found.setdefault(fold_case(stem), []).append(name)
    return {stem: tuple(names) for stem, names in found.items()}


def _stem(licence: str) -> str | None:
    """The folded stem of *licence* if it is one licence, else ``None``; an
    empty stem for a form no List ID takes (``MIT-only``, ``GPL-2.0-only+``),
    which is in no family."""
    value = licence.strip()
    if not _RE_ONE_ID.fullmatch(value):
        return None
    if plus_after_qualifier(value):
        return ""
    bare = strip_plus_operator(value)
    stem = grant_stem(bare)
    if stem != bare and not _RE_GRANTED.match(stem):
        return ""
    if stem == bare and fold_case(stem) in _NO_BARE:
        return ""
    return fold_case(stem)


def family_of(licence: str) -> tuple[str, ...] | None:
    """The families of one licence, by classifier name.

    ``family_of("BSD-3-Clause")`` is ``("BSD License",)``. A licence has as
    many families as classifiers that hold it: ``GPL-3.0-only`` is in ``GNU
    General Public License (GPL)``, ``GNU General Public License v3
    (GPLv3)`` and ``GNU General Public License v3 or later (GPLv3+)``. Its
    ``-only``, ``-or-later`` and ``+`` forms are read as the licence. An ID
    is matched in ASCII case folded.

    Args:
        licence: One SPDX ID, as a declared value gives it.

    Returns:
        The classifier names, sorted; empty for a licence in no family (an
        unknown ID, ``LicenseRef-``, a form no ID takes such as
        ``MIT-only``); ``None`` for an expression (``AND``, ``OR``,
        ``WITH``, brackets) or an empty value.
    """
    stem = _stem(licence)
    if stem is None:
        return None
    return _families().get(stem, ())


def in_family(licence: str, family: str) -> bool | None:
    """Whether one licence is in *family*.

    Args:
        licence: One SPDX ID, as :func:`family_of` takes it.
        family: A classifier name (``BSD License``) or a whole ``License ::``
            classifier.

    Returns:
        Whether it is; ``None`` for a family that is no classifier, or one
        with no members (``OSI Approved``, ``Public Domain``), or a licence
        :func:`family_of` gives ``None`` for.
    """
    name = strip_trove_path(family) or family
    if not members(name):
        return None
    stem = _stem(licence)
    if stem is None:
        return None
    return name in _families().get(stem, ())
