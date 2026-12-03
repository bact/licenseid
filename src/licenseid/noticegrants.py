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

from licenseid.gplheaders import header_grants
from licenseid.types import InternalMatch

__all__ = ["held_to_notice"]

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


def _gnu_licence(license_id: str) -> tuple[str, str] | None:
    """The family and version of the GNU licence *license_id* names, or None
    for another licence."""
    match = _GNU_ID.match(license_id)
    found = (match[1], match[2]) if match else None
    return found if found in _FSF else None


def held_to_notice(
    ranked: Sequence[InternalMatch], text: str, is_pure: bool
) -> list[InternalMatch]:
    """*ranked* without the GNU licences that the GNU notices of *text* do
    not grant; an exact match stays. A licence text (*is_pure*) names other
    versions in its own terms: left as it is."""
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
