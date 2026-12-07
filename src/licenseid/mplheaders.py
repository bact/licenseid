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

from licenseid.mplblock import notice_alone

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
# Another licence beside the notice: its name, a grant ("licensed under",
# "under the terms of", which no MPL notice words), or a choice: Mozilla's
# tri-licence ("Alternatively, the contents of this file may be used under the
# terms of either the GNU General Public License"), a dual notice ("or, at your
# option, under the terms of the Mozilla Public License", "dual licensed",
# "either of"), work taken in under another licence (LibreOffice: "This file
# incorporates work covered by the following license notice", then the Apache
# one). A licence name a notice wraps is still a name: "Apache\n * License".
_RE_OTHER = re.compile(
    r"\b(?:"
    + "|".join(
        (
            # Capitals only: "www.gnu.org" in a comment names no licence;
            # a short name with its version too ("GPLv2", "LGPL2.1+", "BSD3").
            (
                r"(?-i:(?:[AL]?GPL|EUPL|ASL|APL|BSD)(?:[ ]?v?\d+(?:\.\d+)*\+?)?"
                r"|GNU|MIT|0BSD|ISC|CDDL|WTFPL|OFL|EPL|CC0|CC[ -]BY)"
            ),
            # Apache with its version, not the web server ("Apache2").
            r"(?a:Apache)[ -]?v?\d",
            # A licence's own name: a capital word before "License" ("Expat
            # License", "Eclipse Public License", "Qt licenses"); not
            # Mozilla's, nor Exhibit B's "Secondary Licenses". From the start
            # of a word only: inside one ("A-A-A-...") it backtracks.
            (
                r"(?-i:(?<![\w-])"
                r"(?!(?:Mozilla|MPL|Public|Secondary|Software|Source|The|This)\b)"
                rf"[A-Z][\w-]*{_GAP}(?:(?:Public|Software|Source){_GAP})?"
                r"[Ll]icen[cs]es?)"
            ),
            # A short name in lower case after "the" or "GNU" ("the gpl").
            rf"(?a:the|gnu){_GAP}(?a:[al]?gpl)",
            # An SPDX ID of another licence ("Apache-2.0", "CC0-1.0",
            # "LPPL-1.3c").
            r"(?-i:(?<![\w.-])(?!MPL-)[A-Za-z][\w.+-]*-\d+\.\d+[a-z]?)",
            # Short names without a version; X11 not in a path ("/tmp/.X11-unix").
            (
                r"(?-i:NCSA|W3C|PSF|OpenSSL|PostgreSQL|CeCILL|CECILL|LPPL|Unicode-DFS"
                r"|M[Ss]-[A-Z]{2,3}|(?<![./\w-])X11(?![\w-]))"
            ),
            r"(?a:proprietary)",
            # Another licence's terms or disclaimer, unnamed ("is not under
            # the MPL", "redistribution not allowed", Zlib's "implied
            # warranty ... held liable"); MPL-1.1's notice words none.
            rf"(?a:not){_GAP}(?a:under)",
            r"(?a:redistribut)\w*",
            rf"(?a:implied){_GAP}(?a:warranty)",
            _words("held", "liable"),
            r"(?a:zlib|Boost)",
            r"(?a:Unlicense|Artistic)",
            r"(?a:Alternatively)",
            _words("Creative", "Commons"),
            _words("public", "domain"),
            rf"(?a:licen[cs]ed|released){_GAP}(?a:under)",
            _words("under", "the", "terms", "of"),
            rf"(?a:dual)(?:-|{_GAP})(?a:licen[cs]ed)",
            _words("either", "of"),
            _words("at", "your", "option"),
            _words("incorporates", "work", "covered", "by"),
            # Another licence's grant, where its name is not given (MIT's,
            # ISC's, "the same terms as Perl itself").
            rf"(?a:permission){_GAP}(?a:is{_GAP}(?:hereby{_GAP})?granted|to{_GAP}use)",
            _words("same", "terms", "as"),
            # A notice denied ("is not subject to the terms of the Mozilla
            # Public License"). A commercial licence on offer is no second
            # one: the copy at hand is under the MPL (lark's generator).
            _words("not", "subject", "to"),
        )
    )
    + r")(?!\w)",
    re.IGNORECASE,
)


class MplNotice(NamedTuple):
    """The licence an MPL notice grants; *shared* when the input offers or
    holds another licence beside it, so the notice alone is half an answer."""

    license_id: str
    shared: bool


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
        found += [no_copyleft] if no_copyleft else []  # its own paragraph
    start = min(m.start() for m in found)
    end = max(m.end() for m in found)
    stated = {m[1] for m in _RE_STATED_VERSION.finditer(text)}
    shared = (
        len(ids) > 1
        or bool(stated - {min(ids)[4:7]})
        or _RE_OTHER.search(text) is not None
        or not notice_alone(text, start, end)
    )
    return MplNotice(min(ids), shared)
