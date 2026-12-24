# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""No answer where another licence's text fits a fragment as well (roadmap
items 7 and 72).

A fragment that the texts of several licences hold word for word (the GPL's
"How to apply" appendix, which the LGPL-3.0 text holds with the whole GPL;
the "Yoyodyne" sample of LGPL-2.0 and 2.1) scores the same against each:
the sort, not the text, would pick the ID. One licence is one text group:
its same-text twins (``TextParts.same_text``) and its ``-only`` and
``-or-later`` forms, a deprecated ID as its replacement
(``textnames.search_id``). A tie is in the similarity, the fit of the
fragment, at :data:`TIE_SCORE` or more: the scores differ by bonuses that
do not say which text the fragment comes from (GPL-3.0's 1.04 against
LGPL-3.0's 1.005 for the same appendix). The floor a notice marker gives
(0.9025) is another matter (``licenseid.markerfloor``), and an exact text
is never refused. Nor is a top whose whole text the other one holds (the
GPL-3.0 text in the LGPL-3.0 one, MPL-1.1 in NPL-1.1, roadmap item 77): the
fragment is of the text held, whose licence it names. Nor is a top the input
names, and none of those it ties with: by a marker (a notice, a ``License:``
line) or by its List name, version included. FSL-1.1-ALv2 holds the Apache-2.0
file header word for word, and the header of BitTorrent-1.0 fits 1.1 too.

The refusal leaves ``detect()`` no result to say why: :func:`noted` tells the
CLI, which prints ``REASON=several licenses fit``.
"""

import contextlib
import contextvars
import re
from collections.abc import Iterator, Sequence
from math import isclose
from typing import Final

from licenseid.database import LicenseDatabase
from licenseid.dbreads import text_parts
from licenseid.normalize import normalize_text
from licenseid.textnames import search_id
from licenseid.types import CandidateMatch, InternalMatch, RawMatch

__all__ = ["TIE_SCORE", "forget", "noted", "tied_with_another"]

TIE_SCORE: Final = 0.99
_SAME: Final = 1e-4  # fits this close are the same fit, not a near one

_VERSION: Final = re.compile(r"\b(?:version |v)(?=\d)")

# Within noted(): the licences whose answer a tie took.
_NOTED: contextvars.ContextVar["list[str] | None"] = contextvars.ContextVar(
    "licenseid_ties_noted", default=None
)


@contextlib.contextmanager
def noted() -> Iterator["list[str]"]:
    """Within the block, each answer :func:`tied_with_another` refuses is
    noted in the list given: the caller says why there is none."""
    ties: list[str] = []
    token = _NOTED.set(ties)
    try:
        yield ties
    finally:
        _NOTED.reset(token)


def forget() -> None:
    """Drop what was noted: the run that noted it does not answer
    (``licenseid.onebuild``)."""
    ties = _NOTED.get()
    if ties is not None:
        ties.clear()


def tied_with_another(
    settled: Sequence[RawMatch | InternalMatch],
    db: LicenseDatabase,
    marks: Sequence[CandidateMatch] = (),
    norm_input: str = "",
) -> bool:
    """Whether the top of *settled* is a text match, not exact, of score
    and similarity :data:`TIE_SCORE` or more, that a text match of another
    licence ties in similarity, unless the input names the top and none of
    those (*marks*, what the markers read from it, and its words,
    *norm_input*); noted for :func:`noted`."""
    top = settled[0] if settled else None
    if top is None or top["method"] != "text" or top["exact"]:
        return False
    fit = top.get("similarity")  # a short input scores under its fit
    if fit is None or fit < TIE_SCORE or top["score"] < TIE_SCORE:
        return False
    own = _licence(db, top["license_id"])
    others = [
        other["license_id"]
        for other in settled[1:]
        if other["method"] == "text"
        and isclose(other.get("similarity") or 0.0, fit, abs_tol=_SAME)
        and not own & _licence(db, other["license_id"])
        and not _holds(db, other["license_id"], top["license_id"])
    ]
    marked = {mark["license_id"] for mark in marks}
    if not others or (
        _names(db, top["license_id"], marked, norm_input)
        and not any(_names(db, other, marked, norm_input) for other in others)
    ):
        return False
    ties = _NOTED.get()
    if ties is not None:
        ties.append(top["license_id"])
    return True


def _names(
    db: LicenseDatabase, license_id: str, marked: set[str], norm_input: str
) -> bool:
    """Whether an input names *license_id*: *marked* has one of its text
    group, or the words of *norm_input* hold its List name."""
    group = _licence(db, license_id)
    if any(group & _licence(db, mark) for mark in marked):
        return True
    row = db.get_license_details(search_id(license_id))
    name = _spoken(normalize_text(row["name"])) if row else ""
    return bool(name) and f" {name} " in f" {_spoken(norm_input)} "


def _spoken(words: str) -> str:
    """Normalised *words* with "version 1 0" and "v1 0" as "1 0"."""
    return _VERSION.sub("", words)


def _holds(db: LicenseDatabase, outer: str, inner: str) -> bool:
    """Whether the normalised text of *outer* holds that of *inner* whole."""
    held = db.get_search_text(search_id(inner))
    return bool(held) and held in db.get_search_text(search_id(outer))


def _licence(db: LicenseDatabase, license_id: str) -> frozenset[str]:
    """The IDs of one licence's text group, each without ``-only`` or
    ``-or-later``: *license_id* and its same-text twins."""
    row = search_id(license_id)
    parts = text_parts(db).get(row)
    members = (row, *(parts.same_text if parts else ()))
    return frozenset(_bare(m) for m in members)


def _bare(license_id: str) -> str:
    return license_id.removesuffix("-only").removesuffix("-or-later")
