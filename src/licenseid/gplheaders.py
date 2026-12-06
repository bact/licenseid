# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The GNU GPL, LGPL and AGPL notice headers of a text: each grant, the
licence ID it names (``GPL-2.0-or-later``), and whether the font exception
of the GPL stands beside it. Pure: the caller looks the IDs up
(``markers.MarkerDetector``).

Every keyword ignores case in ASCII only (``(?a:...)``), as the other
readers (``tests/test_readers_case.py``).
"""

import re
from collections.abc import Iterator
from typing import NamedTuple

from licenseid.classify import OR_LATER_PHRASE

# Font-exception-2.0: "As a special exception...embed this font..."
_RE_FONT_EXCEPTION = re.compile(
    r"(?a:as)\s+a\s+(?a:special)\s+(?a:exception).{0,400}embed\s+(?a:this)\s+font",
    re.IGNORECASE | re.DOTALL,
)

# GPL/LGPL/AGPL copyright notice header detection.
# Matches "GNU [Lesser|Library|Affero] General Public License".
# White space between two words of a notice, with the comment marks of a
# wrapped line ("Public\n * License"); not \s+[\s*#/]*, which backtracks.
_GAP = r"\s[\s*#/]*"
_RE_GPL_FAMILY = re.compile(
    rf"GNU{_GAP}((?a:Lesser|Library|Affero){_GAP})?General{_GAP}(?a:Public)"
    rf"{_GAP}(?a:License)",
    re.IGNORECASE,
)
# Version number appearing in or near the license grant.
# "either version 2" / "version 2.1" / "v3" / "GPLv3"; a "v" inside a
# word ("rev 3") is none.
_RE_GPL_VERSION = re.compile(
    rf"(?:(?a:either){_GAP})?(?a:(?:(?<![a-z])|(?<=gpl))v(?:ersion)?)(?:{_GAP})?"
    r"(\d+(?:\.\d+)?)",
    re.IGNORECASE,
)
# "or later" signals within the license grant window: the phrases every
# other reader uses (classify.OR_LATER_PHRASE), so a header reads the same
# here as in the tie-breaker. "either version" alone implies "or any later
# version" in GPL boilerplate.
_RE_GPL_OR_LATER = re.compile(
    OR_LATER_PHRASE.pattern + r"|\b(?a:either)\s+(?a:version)\b", re.IGNORECASE
)

# After a version, a grant no reader here reads ("version 3 or greater",
# "and later", "3+"), and anywhere, a second licence ("dual licensed"): the
# notice is no sure "-only" (item 73's review).
_RE_UNREAD_GRANT = re.compile(
    rf"\s*\+|,?{_GAP}(?a:or|and){_GAP}(?a:greater|above|higher|later)\b",
    re.IGNORECASE,
)
_RE_DUAL = re.compile(r"\b(?a:dual(?:ly)?)[- ](?a:licen[cs]ed)\b", re.IGNORECASE)

# Where the licence text, not a notice, speaks of the "or later" wording.
_APPENDIX = "How to Apply These Terms to Your New Programs"
# Section 9 (GPL-2.0) or Section 14 (GPL-3.0) explains "or later" without
# being a grant itself.
_TERMS_GPL_2 = (
    "specifies a version number of this License which applies to it "
    'and "any later version"'
)
_TERMS_GPL_3 = (
    "specifies that a certain numbered version of the GNU General Public License"
)
# How far after the licence's name its version and grant are read: 1000
# characters covers the typical notice.
_WINDOW = 1000


class HeaderGrant(NamedTuple):
    """One grant of a GNU notice header."""

    license_id: str  # "GPL-2.0-or-later"
    family: str  # "GPL", "LGPL" or "AGPL"
    or_later: bool
    doubted: bool = False  # "-only" read, but other words may grant more


class _Anchors(NamedTuple):
    """Where the licence text itself speaks of "or later" (-1: nowhere)."""

    appendix: int
    terms: int


def header_grants(text: str) -> Iterator[HeaderGrant]:
    """Each grant of a GNU notice header in *text*, in order: a licence name
    with a version after it, read "or later" where the window after the name
    grants it. Repeats are left to the caller."""
    anchors = _anchors(text)
    matches = list(_RE_GPL_FAMILY.finditer(text))
    for i, m in enumerate(matches):
        # The window is capped at the next GPL-family match (if any) so a
        # second, nearby grant's own or-later wording can't leak into it.
        next_start = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        window_end = min(len(text), m.end() + _WINDOW, next_start)
        version = _RE_GPL_VERSION.search(text[m.start() : window_end])
        if not version:
            continue
        or_later = _or_later(text, window_end, anchors, m.start())
        family = _family((m.group(1) or "").strip().lower())
        suffix = "-or-later" if or_later else "-only"
        doubted = not or_later and (
            _RE_UNREAD_GRANT.match(text, m.start() + version.end()) is not None
            or _RE_DUAL.search(text) is not None
        )
        yield HeaderGrant(
            f"{family}-{_version(version.group(1))}{suffix}", family, or_later, doubted
        )


def has_font_exception(text: str) -> bool:
    """Whether *text* holds the font exception of the GPL ("As a special
    exception...embed this font")."""
    return _RE_FONT_EXCEPTION.search(text) is not None


def _anchors(text: str) -> _Anchors:
    """Where the GPL's appendix and its own explanation of "or later" start."""
    terms = text.find(_TERMS_GPL_2)
    if terms == -1:
        terms = text.find(_TERMS_GPL_3)
    return _Anchors(text.find(_APPENDIX), terms)


def _version(number: str) -> str:
    """A version as the List writes it: "2" is "2.0", "2.1" stays."""
    return number if "." in number else number + ".0"


def _family(modifier: str) -> str:
    """The GPL family from the regex's captured modifier group."""
    if "lesser" in modifier or "library" in modifier:
        return "LGPL"
    if "affero" in modifier:
        return "AGPL"
    return "GPL"


def _or_later(text: str, window_end: int, anchors: _Anchors, match_start: int) -> bool:
    """Detect the raw "or later" signal within the grant's lookahead
    window, then suppress it if the match falls in the GPL appendix's
    sample notice or near the license's own explanation of the "or
    later" wording (Section 9/14) — both mention the phrase without
    being an actual grant."""
    window = text[match_start:window_end]
    if not _RE_GPL_OR_LATER.search(window):
        return False
    if _in_sample_notice(text, anchors.appendix, match_start):
        return False
    # Within a reasonable distance of the terms explanation (e.g. within the
    # same paragraph), it is likely just the terms.
    return not (anchors.terms != -1 and abs(match_start - anchors.terms) < 500)


def _in_sample_notice(text: str, appendix: int, match_start: int) -> bool:
    """Whether the match at *match_start* is the sample notice of the GPL's
    appendix.

    The canonical GPL appendix places a "<one line to give the program's
    name...>" placeholder, then a "Copyright (C) <year> <name of author>"
    line, then the grant sentence — in that order, ~220 chars apart in the
    actual upstream text (measured directly against the real GPL-2.0
    appendix). Require BOTH anchors, in that order, within a tight
    backward-only window: the placeholder alone is too generic to trust on
    its own — a document can legitimately quote it elsewhere (e.g.
    contributor guidance on how to license new code) while stating its own,
    separate, real or-later grant nearby, and a placeholder-only check would
    wrongly suppress that real grant."""
    if appendix == -1 or match_start <= appendix:
        return False
    lookback_start = max(appendix, match_start - 300)
    preceding = text[lookback_start:match_start].lower()
    placeholder = preceding.find("one line to give the program's name")
    return placeholder != -1 and "copyright (c" in preceding[placeholder:]
