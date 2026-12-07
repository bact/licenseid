# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The Mozilla Public License notice of a text (Exhibit A of each version):
the licence it grants and whether the input is that notice alone
(``mplblock.notice_alone``). Pure: the caller looks the ID up
(``markers.MarkerDetector``).

Every keyword ignores case in ASCII only (``(?a:...)``), as the other
readers (``tests/test_readers_case.py``).
"""

import re
from typing import NamedTuple

from licenseid.gplheaders import header_grants
from licenseid.mplblock import notice_alone

# White space between two words of a notice, with the comment marks of a
# wrapped line ("Public\n * License", "Incompatible With\n-- Secondary"): the
# line marks ``mplblock`` takes off. Not \s+[...]*, which backtracks.
_GAP = r"\s[\s*#/;%'!-]*"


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
# Exhibit B: the notice of MPL-2.0-no-copyleft-exception ("This Source Code
# Form is "Incompatible With Secondary Licenses""), its own sentence.
_RE_NO_COPYLEFT = re.compile(
    rf"{_words('Source', 'Code', 'Form', 'is')}{_GAP}[\"\u201c]?"
    rf"{_words('Incompatible', 'With', 'Secondary', 'Licenses')}",
    re.IGNORECASE,
)
# The words of Exhibit B in any wording: where the strict reader above
# misses them (other quotes, other comment marks), the notice is no plain
# MPL-2.0 either.
_RE_SECONDARY = re.compile(
    _words("Incompatible", "With", "Secondary", "Licen[cs]es"), re.IGNORECASE
)
# MPL-1.0 and MPL-1.1: "The contents of this file are subject to the Mozilla
# Public License Version 1.1".
_RE_MPL_1 = re.compile(
    rf"{_words('subject', 'to', 'the')}{_GAP}{_MOZILLA},?{_GAP}"
    rf"(?a:Version){_GAP}(1\.[01])\b",
    re.IGNORECASE,
)
# The licence text itself, whose Exhibit A is a sample of the notice.
# "Exhibit A" as its heading writes it, not "loops exhibit a cost".
_RE_EXHIBIT_A = re.compile(r"\b(?:Exhibit|EXHIBIT)\s+A\b")


class MplNotice(NamedTuple):
    """The licence an MPL notice grants; *shared* when the input offers or
    holds anything beside it but lines without licence words, so the notice
    is no answer of its own."""

    license_id: str
    shared: bool
    other: bool = False


# A version line of MPL-1.1's frame or an MPL SPDX tag: one of another
# version than the notice's is a second licence.
_RE_STATED_VERSION = re.compile(
    r"(?a:Version:\s*MPL\s*|SPDX-License-Identifier:\s*MPL-)(\d\.\d)",
    re.IGNORECASE,
)


def mpl_notice(text: str) -> MplNotice | None:
    """The MPL notice of *text*, or None: none, or the licence text itself."""
    if _RE_EXHIBIT_A.search(text):
        return None
    found = [*_RE_MPL_1.finditer(text), *_RE_MPL_2.finditer(text)]
    if not found:
        return None
    ids = {f"MPL-{m[1]}" for m in found if m.re is _RE_MPL_1}
    if any(m.re is _RE_MPL_2 for m in found):
        no_copyleft = _RE_NO_COPYLEFT.search(text)
        if not no_copyleft and _RE_SECONDARY.search(text):
            return None  # Exhibit B in words the reader does not know
        ids.add("MPL-2.0-no-copyleft-exception" if no_copyleft else "MPL-2.0")
    stated = {m[1] for m in _RE_STATED_VERSION.finditer(text)}
    # Another licence's notice beside it: a GNU one (Mozilla's tri-licence)
    # or another MPL version. Two licences, neither the answer.
    other = len(ids) > 1 or next(header_grants(text), None) is not None
    shared = other or bool(stated - {min(ids)[4:7]}) or not notice_alone(text)
    return MplNotice(min(ids), shared, other)
