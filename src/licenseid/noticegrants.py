# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A text match that a GNU notice of the input contradicts is no answer.

GNU notices of different versions share most of their words: the Linux
kernel's notice of GPL version 2 with its "675 Mass Ave" paragraph is,
word for word but the number, the notice in GPL-1.0's own text, which then
wins on similarity. Where the input grants a GNU licence
(``gplheaders.header_grants``), a match of another GNU licence (another
version, or another of GPL, LGPL and AGPL) is held back. Item 86 of the
roadmap; measured in ``working-docs/design/licence-headers-evidence.md``.
"""

import re
from collections.abc import Sequence
from typing import Final

from licenseid.gplheaders import denies_a_grant, header_grants
from licenseid.resolvefirst import MIN_TEXT_WORDS
from licenseid.types import CandidateMatch, InternalMatch

__all__ = ["held_off_denied", "held_to_notice", "short_notice"]

# The GNU licence an ID names: "LGPL-2.1-or-later" is ("LGPL", "2.1").
_GNU_ID = re.compile(r"((?:A|L)?GPL)-(\d+\.\d+)", re.ASCII)
# The versions the FSF published: AGPL-1.0 is Affero's, not GNU's, and a
# number a notice reader took from other words ("Gnomovision version 69",
# the GPL's appendix) is no grant.
_FSF = frozenset(
    {
        ("GPL", "1.0"),
        ("GPL", "2.0"),
        ("GPL", "3.0"),
        ("LGPL", "2.0"),
        ("LGPL", "2.1"),
        ("LGPL", "3.0"),
        ("AGPL", "3.0"),
    }
)


# The part of a licence's text an input holds, from which on the text stands
# for itself whatever a sentence beside it denies.
_HELD: Final = 0.5


def _gnu_licence(license_id: str) -> tuple[str, str] | None:
    """The family and version of the GNU licence *license_id* names, or None
    for another licence."""
    match = _GNU_ID.match(license_id)
    found = (match[1], match[2]) if match else None
    return found if found in _FSF else None


def held_to_notice(
    ranked: Sequence[InternalMatch],
    text: str,
    is_pure: bool,
    short: frozenset[str] = frozenset(),
) -> list[InternalMatch]:
    """*ranked* without the GNU licences that the GNU notices of *text* do
    not grant; an exact match stays. A licence text (*is_pure*) names other
    versions in its own terms: left as it is. Where a short input's notice
    grants *short* (:func:`short_notice`), only those stay."""
    if short:
        return [match for match in ranked if match["license_id"] in short]
    if is_pure:
        return list(ranked)
    granted = {_gnu_licence(grant.license_id) for grant in header_grants(text)}
    granted.discard(None)
    if not granted:
        return list(ranked)
    return [
        match
        for match in ranked
        if match["exact"] or _gnu_licence(match["license_id"]) in granted | {None}
    ]


def held_off_denied(
    ranked: Sequence[InternalMatch], text: str, stated: Sequence[CandidateMatch]
) -> list[InternalMatch]:
    """*ranked* without the GNU licences that only the words of a denial in
    *text* are like ("not under the terms of the GNU General Public License"
    is near the LGPL's own notice). Those *stated* in a field, under a
    heading or in a sentence stay, and those whose text the input holds."""
    if not denies_a_grant(text):
        return list(ranked)
    marked = {candidate["license_id"] for candidate in stated}
    return [
        match
        for match in ranked
        if match["exact"]
        or match["coverage"] >= _HELD
        or match["license_id"] in marked
        or _gnu_licence(match["license_id"]) is None
    ]


def short_notice(
    candidates: Sequence[CandidateMatch], norm_input: str
) -> frozenset[str]:
    """The licences the notice *candidates* of an input under
    :data:`~licenseid.resolvefirst.MIN_TEXT_WORDS` words (*norm_input*)
    grant: only they may answer it. A text match of one sentence finds it in
    other licences' texts (``3D-Slicer-1.0`` 0.9 for "Licensed under the GNU
    General Public License v2.0"). Empty from that count on."""
    if len(norm_input.split()) >= MIN_TEXT_WORDS:
        return frozenset()
    return frozenset(c["license_id"] for c in candidates)
