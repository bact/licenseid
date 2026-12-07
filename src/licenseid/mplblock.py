# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Whether the comment block of a Mozilla Public License notice holds the
notice alone: an allowlist, so a notice answers only where every other line
of its block is one a notice header is known to carry (a copyright, an
author, a mode line, an MPL SPDX tag). Any other words there, another
licence's in any wording, leave the notice half an answer. Pure: the caller
finds the notice (``mplheaders.mpl_notice``).

Every keyword ignores case in ASCII only (``(?a:...)``), as the other
readers (``tests/test_readers_case.py``).
"""

import re
from typing import Final

# A line comment: its mark starts the line. "*" is a line of a block comment.
_RE_LINE_MARK = re.compile(r"[ \t]*(?:#|//|--|;|%|!|')")
# The marks of a block comment, each opener with its closer: C, XML,
# Python's docstring, Haskell, Pascal.
_CLOSER_OF: Final = {
    "/*": "*/",
    "<!--": "-->",
    '"""': '"""',
    "'''": "'''",
    "{-": "-}",
    "(*": "*)",
}
_RE_BLOCK_MARK = re.compile(
    "|".join(re.escape(mark) for mark in sorted({*_CLOSER_OF, *_CLOSER_OF.values()}))
)
# The comment marks round a line's words.
_RE_MARKS = re.compile(r"^[\s#/*;%!<>\-\"'(){}=]+|[\s#/*;%!<>\-\"'(){}=]+$")


def _sentence(words: str) -> str:
    """*words* as a pattern: any white space between them, either quote."""
    return r"\s+".join(
        re.escape(word).replace('"', '["\u201c\u201d]') for word in words.split()
    )


_URL = r"\S+?"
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

# Words no line kept below may hold: another licence, a grant or a denial.
_RE_LICENCE_WORD = re.compile(
    r"(?a:licen[cs]|lizen|permi[st]|warrant|distribut|terms|subject|govern"
    r"|domain|gpl|bsd|\bmit\b|apache)",
    re.IGNORECASE,
)
# The lines a notice header is known to carry beside the notice. Each is
# matched whole, after its comment marks are taken off.
_KEPT_LINES: Final = (
    r"(?:Portions\s+)?(?:Copyright\b|\(c\)|\u00a9).*",
    r"All\s+rights\s+reserved\.?",
    (
        r"(?:Original\s+|Main\s+)?(?:Authors?|Contributors?(?:\s*\(s\))?"
        r"|Maintainers?)\s*:.*"
    ),
    r"(?:Written|Created)\s+by\b.*",
    # A name and an e-mail address: a list of authors or contributors.
    r"[^<>()@]*[<(]?[\w.+-]+@[\w-]+(?:\.[\w-]+)+[>)]?",
    r"This\s+file\s+is\s+(?:a\s+)?part\s+of\s+[^.;:]{1,80}\.?",
    # An editor's mode line, its "-*-" taken off with the marks ("Mode: C++;
    # tab-width: 4"), and Vim's.
    r"(?:Mode|tab-width|indent-tabs-mode|c-basic-offset)\s*:.*",
    r"(?:vim?|ex|kate):.*",
    r".*coding[:=]\s*[\w.-]+.*",
    r"SPDX-File(?:CopyrightText|Contributor):.*",
    # MPL-1.1's header: its blanks.
    r"The\s+Original\s+Code\s+is\b.*",
    r"The\s+Initial\s+Developer\s+of\s+the\s+Original\s+Code\s+is\b.*",
    r"Portions\s+created\s+by\b.*",
    r"the\s+Initial\s+Developer\.\s+All\s+Rights\s+Reserved\.?",
)
_RE_KEPT = re.compile(rf"(?a:{'|'.join(_KEPT_LINES)})", re.IGNORECASE)
# Lines that name the MPL itself, so no licence word bars them: MPL-1.1's
# frame ("***** BEGIN LICENSE BLOCK *****", its stars taken off) and version
# line, and an SPDX tag of the notice's licence.
_RE_MPL_LINE = re.compile(
    r"(?a:(?:BEGIN|END)\s+LICENSE\s+BLOCK|Version:\s*MPL\s*1\.[01]"
    r"|SPDX-License-Identifier:\s*MPL-(?:2\.0(?:-no-copyleft-exception)?|1\.[01]))",
    re.IGNORECASE,
)


# A blank of MPL-1.1's filled on the next line ("The Initial Developer of the
# Original Code is\nNetscape Communications Corporation.").
_RE_WRAPPED_IS = re.compile(r"(?<=\b(?a:is))\n", re.IGNORECASE)


def _open_comment(text: str, start: int) -> tuple[int, str] | None:
    """Where the block comment open at *start* of *text* opens, and its
    closer; None where none is open. One pass over the marks, in order."""
    opened: tuple[int, str] | None = None
    for mark in _RE_BLOCK_MARK.finditer(text, 0, start):
        if opened is None:
            if mark[0] in _CLOSER_OF:
                opened = (mark.start(), _CLOSER_OF[mark[0]])
        elif mark[0] == opened[1]:
            opened = None
    return opened


def _block(text: str, start: int, end: int) -> list[str]:
    """The lines of the comment block round *start* to *end* of *text*: the
    block comment they are in, else the run of line comments with the mark
    of the first line, else their paragraph."""
    opened = _open_comment(text, start)
    if opened is not None:
        close = text.find(opened[1], end)
        return text[opened[0] : None if close < 0 else close].split("\n")
    lines = text.split("\n")
    first = text.count("\n", 0, start)
    last = text.count("\n", 0, end)
    mark = _RE_LINE_MARK.match(lines[first])

    def inside(line: str) -> bool:
        if mark is None:
            return bool(line.strip())
        return line.lstrip().startswith(mark.group().strip())

    while first > 0 and inside(lines[first - 1]):
        first -= 1
    while last + 1 < len(lines) and inside(lines[last + 1]):
        last += 1
    return lines[first : last + 1]


def _kept(words: str) -> bool:
    """*words*, a line without its marks, is one a notice header carries."""
    if not words or _RE_MPL_LINE.fullmatch(words):
        return True
    return _RE_KEPT.fullmatch(words) is not None and not _RE_LICENCE_WORD.search(words)


def notice_alone(text: str, start: int, end: int) -> bool:
    """Whether the comment block of the notice at *start* to *end* of *text*
    holds the notice and lines a notice header is known to carry only."""
    words = "\n".join(
        _RE_MARKS.sub("", line)
        for line in _block(text, start, end)
        if not line.startswith("#!")  # the interpreter line
    )
    rest = _RE_WRAPPED_IS.sub(" ", _RE_NOTICE.sub("\n", words))
    return all(_kept(line) for line in rest.split("\n"))
