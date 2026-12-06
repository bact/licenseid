# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The Mozilla Public License notice of a text (Exhibit A of each version):
the licence it grants and whether the input offers another licence beside
it. Pure: the caller looks the ID up (``markers.MarkerDetector``).

Every keyword ignores case in ASCII only (``(?a:...)``), as the other
readers (``tests/test_readers_case.py``).
"""

import re
from typing import NamedTuple

# White space between two words of a notice, with the comment marks of a
# wrapped line ("Public\n * License"); not \s+[\s*#/]*, which backtracks.
_GAP = r"\s[\s*#/]*"


def _words(*words: str) -> str:
    """*words* one gap apart, each ignoring case in ASCII only."""
    return _GAP.join(f"(?a:{word})" for word in words)


_MOZILLA = _words("Mozilla", "Public", "License")
# MPL-2.0's Exhibit A: "This Source Code Form is subject to the terms of the
# Mozilla Public License, v. 2.0", or its second sentence after the name
# alone, as a notice of several licences words it ("1) The Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this file").
_V2 = rf",?{_GAP}(?a:v\.?|version)(?:{_GAP})?2\.0"
_RE_MPL_2 = re.compile(
    rf"{_words('subject', 'to', 'the', 'terms', 'of', 'the')}{_GAP}{_MOZILLA}{_V2}"
    rf"|{_MOZILLA}{_V2}\.?{_GAP}"
    rf"{_words('If', 'a', 'copy', 'of', 'the', 'MPL', 'was', 'not', 'distributed')}",
    re.IGNORECASE,
)
# Exhibit B: the notice of MPL-2.0-no-copyleft-exception.
_RE_NO_COPYLEFT = re.compile(
    _words("Incompatible", "With", "Secondary", "Licenses"), re.IGNORECASE
)
# MPL-1.0 and MPL-1.1: "The contents of this file are subject to the Mozilla
# Public License Version 1.1".
_RE_MPL_1 = re.compile(
    rf"{_words('subject', 'to', 'the')}{_GAP}{_MOZILLA},?{_GAP}"
    rf"(?a:Version){_GAP}(1\.[01])\b",
    re.IGNORECASE,
)
# The licence text itself, whose Exhibit A is a sample of the notice.
_RE_EXHIBIT_A = re.compile(r"\b(?a:Exhibit)\s+A\b", re.IGNORECASE)
# Another licence offered beside the notice: Mozilla's tri-licence
# ("Alternatively, the contents of this file may be used under the terms of
# either the GNU General Public License"), a dual notice ("or, at your option,
# under the terms of the Mozilla Public License"), work taken in under another
# licence (LibreOffice: "This file incorporates work covered by the following
# license notice", then the Apache one).
_RE_OTHER = re.compile(
    rf"{_words('Alternatively')},?{_GAP}{_words('the', 'contents', 'of', 'this')}"
    rf"|{_words('at', 'your', 'option')}"
    rf"|{_words('incorporates', 'work', 'covered', 'by')}",
    re.IGNORECASE,
)


class MplNotice(NamedTuple):
    """The licence an MPL notice grants; *shared* when the input offers or
    holds another licence beside it, so the notice alone is half an answer."""

    license_id: str
    shared: bool


def mpl_notice(text: str) -> MplNotice | None:
    """The MPL notice of *text*, or None: none, or the licence text itself."""
    if _RE_EXHIBIT_A.search(text):
        return None
    ids = {f"MPL-{m[1]}" for m in _RE_MPL_1.finditer(text)}
    if _RE_MPL_2.search(text):
        no_copyleft = _RE_NO_COPYLEFT.search(text)
        ids.add("MPL-2.0-no-copyleft-exception" if no_copyleft else "MPL-2.0")
    if not ids:
        return None
    shared = len(ids) > 1 or _RE_OTHER.search(text) is not None
    return MplNotice(min(ids), shared)
