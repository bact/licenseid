# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""
One build of the database for one call of ``detect()``.
"""

from collections.abc import Callable, Sequence
from typing import TypeVar

from licenseid.database import LicenseDatabase
from licenseid.dbreads import list_texts, snapshot
from licenseid.textties import forget
from licenseid.warning import Said, give, held

_R = TypeVar("_R")
_T = TypeVar("_T")


def one_build(
    db: LicenseDatabase,
    public: Callable[[_R], _T],
    match: Callable[[], _R],
    keep: Callable[[_T, Sequence[tuple[Said, bool]], str | None], None] | None = None,
) -> _T:
    """*public* of *match* in one ``reading()`` block of *db*, from one build
    of it.

    An ``update`` that lands during the block (the stamps read at its start
    and at its end differ, ``dbcache.ListTexts.stamp``) can mix two builds'
    reads: the reads outside Tier 1's transaction (the
    fingerprint hits, the ``lists`` metadata) may be the new build's. Then
    both run once more, in one read transaction (``snapshot``), which an
    ``update`` cannot cross. Not the first time: in rollback-journal mode a
    transaction held through Tier 2 would hold back every ``update``'s
    commit. The warnings of the first run are held back (``warning.held``):
    given if it answers, dropped if the second run does, which gives its
    own. *keep* (``licenseid.answercache``) is told the answer of a first
    run, with its warnings and the stamp of its build.
    """
    with db.reading():
        texts = list_texts(db)
        first = texts.stamp()
        with held() as said:
            found = public(match())
        if texts.stamp() == first:
            give(said)
            if keep is not None:
                keep(found, said, first)
            return found
    forget()  # a tie of the first run
    with snapshot(db):
        return public(match())
