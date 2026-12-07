# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Whether an input is a Mozilla Public License notice alone: every line of
it but the notice is blank, comment marks, or a line no licence words (an
editor's mode line, "All rights reserved", an MPL SPDX tag, MPL-1.1's frame
and version line). A copyright line, a name, prose or code beside the notice
leaves the text tier to answer, as without the notice: a list of the words a
header may carry was never complete (PR #320). Pure: the caller finds the
notice (``mplheaders.mpl_notice``).

Every keyword ignores case in ASCII only (``(?a:...)``), as the other
readers (``tests/test_readers_case.py``).
"""

import re
import string
from typing import Final

# The comment marks round a line's words, taken off with ``str.strip`` (a
# pattern anchored at the end backtracks over a long run of them).
_MARKS: Final = "#/*;%!<>-\"'(){}=" + string.whitespace


def _sentence(words: str) -> str:
    """*words* as a pattern: any white space between them, either quote."""
    return r"\s+".join(
        re.escape(word).replace('"', '["\u201c\u201d]') for word in words.split()
    )


# The notice's address: Mozilla's or the MPL's, not another licence's.
_URL = r"\S*?(?:mozilla\.org|\bmpl\b)\S*?"
# Exhibit A of MPL-2.0 and Exhibit B, and Exhibit A of MPL-1.0 and MPL-1.1
# with its blanks (the original code, its developer, the contributors) left to
# the line rules below.
_NOTICES: Final = (
    _sentence(
        "This Source Code Form is subject to the terms of the Mozilla Public License,"
    )
    + r"?\s+(?:v\.?|version)\s*2\.0\.\s+"
    + _sentence(
        "If a copy of the MPL was not distributed with this file, You can obtain one at"
    )
    + rf"\s+{_URL}\.?(?=\s|$)",
    _sentence(
        'This Source Code Form is "Incompatible With Secondary Licenses", '
        "as defined by the Mozilla Public License, v. 2.0."
    ),
    _sentence("The contents of this file are subject to the Mozilla Public")
    + r"\s+"
    + _sentence("License Version")
    + r"\s+1\.[01]\s+"
    + _sentence(
        '(the "License"); you may not use this file except in compliance '
        "with the License. You may obtain a copy of the License at"
    )
    + rf"\s+{_URL}(?:\s+"
    + _sentence(
        'Software distributed under the License is distributed on an "AS '
        'IS" basis, WITHOUT WARRANTY OF ANY KIND, either'
    )
    + r"\s+express(?:ed)?\s+"
    + _sentence(
        "or implied. See the License for the specific language governing "
        "rights and limitations under the License."
    )
    + r")?(?=\s|$)",
)
_RE_NOTICE = re.compile(rf"(?a:{'|'.join(_NOTICES)})", re.IGNORECASE)

# A line no pattern below runs over: longer, it is no header line.
_MAX_LINE: Final = 200
# An option of a mode line: Emacs's known keys, Vim's lower-case options
# with at least one value ("vim: set ts=8 sts=2 et:"), so no prose passes.
_EMACS_KEY = (
    r"(?:Mode|coding|tab-width|indent-tabs-mode|c-basic-offset|fill-column"
    r"|py-indent-offset|js-indent-level)\s*:\s*[\w+.#-]+"
)
_VIM_OPTION = r"(?-i:[a-z]+)(?:=[\w.,+-]*)?"
# Lines that hold no licence: the rights reserved, an editor's mode line (its
# "-*-" taken off with the marks), Vim's, an MPL SPDX tag, MPL-1.1's frame
# ("***** BEGIN LICENSE BLOCK *****", its stars taken off) and version line.
# :mod:`licenseid.mplheaders` checks that a stated version is the notice's.
_RE_FIXED = re.compile(
    r"(?a:(?:the\s+Initial\s+Developer\.\s+)?All\s+rights\s+reserved\.?"
    rf"|{_EMACS_KEY}(?:\s*;\s*{_EMACS_KEY})*\s*;?"
    rf"|(?:vim?|ex):\s*(?:set?\s+)?(?=[^=]*=){_VIM_OPTION}(?:\s+{_VIM_OPTION})*:?"
    r"|(?:BEGIN|END)\s+LICENSE\s+BLOCK|Version:\s*MPL\s*\d\.\d"
    r"|SPDX-License-Identifier:\s*MPL-(?:2\.0(?:-no-copyleft-exception)?|1\.[01]))",
    re.IGNORECASE,
)


def notice_alone(text: str) -> bool:
    """Whether *text* is an MPL notice and lines without licence words: a
    copy of the notice alone, its comment marks or frame round it."""
    words = "\n".join(line.strip(_MARKS) for line in text.split("\n"))
    rest = _RE_NOTICE.sub("\n", words)
    return all(
        not line or (len(line) <= _MAX_LINE and _RE_FIXED.fullmatch(line))
        for line in rest.split("\n")
    )
