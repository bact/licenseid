# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Whether an input is a Mozilla Public License notice alone: an allowlist,
so a notice answers only where the input is its comment block, or a framed
licence block in a licence file, and every other line there is one a notice
header is known to carry (a copyright, an author, a mode line, an MPL SPDX
tag). Any other words, another licence's in any wording, leave the notice
half an answer. Pure: the caller finds the notice
(``mplheaders.mpl_notice``).

Every keyword ignores case in ASCII only (``(?a:...)``), as the other
readers (``tests/test_readers_case.py``).
"""

import re
import string
import unicodedata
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
# The comment marks round a line's words, taken off with ``str.strip`` (a
# pattern anchored at the end backtracks over a long run of them).
_MARKS: Final = "#/*;%!<>-\"'(){}=" + string.whitespace


def _sentence(words: str) -> str:
    """*words* as a pattern: any white space between them, either quote."""
    return r"\s+".join(
        re.escape(word).replace('"', '["\u201c\u201d]') for word in words.split()
    )


# The notice's address: Mozilla's or the MPL's, not another licence's.
_URL = r"\S*?(?:mozilla\.org|mpl)\S*?"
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

# Words no line kept below may hold: another licence, a grant, a denial.
_RE_LICENCE_WORD = re.compile(
    r"(?a:licen[cs]|lizen|permi[st]|warrant|distribut|terms|subject|govern"
    r"|domain|gpl|bsd|\bmit\b|apache|under|dual|propriet|confiden|unauthori"
    r"|openssl|unicode|cecill|lppl|ncsa|\bpsf\b|copying|\b(?:isc|wtfpl|eupl|upl"
    r"|expat|zlib|x11|cc0|cc-\w+|cddl|epl|ofl|w3c|beerware|unlicense"
    r"|artistic|sleepycat|boost)\b)",
    re.IGNORECASE,
)
# A word joined to a short code in capitals: an ID ("MS-PL", "CeCILL-B",
# "Unicode-DFS-2016"), not a name ("Jean-Pierre").
_RE_ID_WORD = re.compile(r"(?<![\w-])\w+-[A-Z]+(?![a-z])")
# A header line has a few words: longer, it is no header line, and no
# pattern below runs over a long one.
_MAX_LINE: Final = 200
# Lines without free text: the rights reserved, an editor's mode line (its
# "-*-" taken off with the marks: "Mode: C++; tab-width: 4"), Vim's.
_RE_FIXED = re.compile(
    r"(?a:(?:the\s+Initial\s+Developer\.\s+)?All\s+rights\s+reserved\.?"
    r"|(?:Mode|coding|tab-width|indent-tabs-mode|c-basic-offset|fill-column"
    r"|py-indent-offset|js-indent-level)\s*:\s*[\w+.#-]+"
    r"(?:\s*;\s*[\w-]+\s*:\s*[\w+.#-]+)*\s*;?"
    r"|(?:vim?|ex):\s*(?:set?\s+)?[\w=:+.,-]+(?:\s+[\w=:+.,-]+)*:?)",
    re.IGNORECASE,
)
# The label of a line whose text after it is a list of names.
_RE_LABEL = re.compile(
    r"(?a:(?:Portions\s+)?Copyright(?:\s*(?:\(c\)|\u00a9))?|\(c\)|\u00a9"
    r"|(?:Original\s+|Main\s+)?(?:Authors?|Contributors?(?:\s*\(s\))?"
    r"|Maintainers?)\s*:|(?:Written|Created)\s+by"
    r"|SPDX-File(?:CopyrightText|Contributor):"
    r"|This\s+file\s+is\s+(?:a\s+)?part\s+of|The\s+Original\s+Code\s+is"
    r"|The\s+Initial\s+Developer\s+of\s+the\s+Original\s+Code\s+is"
    r"|Portions\s+created\s+by(?:\s+the\s+Initial\s+Developer\s+are\s+Copyright"
    r"(?:\s*\(C\))?)?)",
    re.IGNORECASE,
)
# One item of a list of names: a year or a span, an e-mail address, a "(c)",
# "(Original Author)" (its ")" may go with the marks), a word of letters, a
# separator.
_RE_NAME_ITEM = re.compile(
    r"\s*(?:(?P<year>\d{4}(?:\s*[-\u2013]\s*\d{2,4})?)"
    r"|(?P<address>[<(]?[\w.+-]+@[\w-]+(?:\.[\w-]+)+[>)]?)"
    r"|\((?ai:c|(?:Original\s+)?Authors?)\)?|\u00a9"
    r"|(?P<word>[^\W\d_](?:[^\W\d_]|['.&])*(?:-[^\W\d_](?:[^\W\d_]|['.&])*)*)"
    r"|(?P<separator>[,;&]))"
)
# Lines that name the MPL itself, so no licence word bars them: MPL-1.1's
# frame ("***** BEGIN LICENSE BLOCK *****", its stars taken off) and version
# line, and an SPDX tag of the notice's licence.
_RE_MPL_LINE = re.compile(
    r"(?a:(?:BEGIN|END)\s+LICENSE\s+BLOCK|Version:\s*MPL\s*1\.[01]"
    r"|SPDX-License-Identifier:\s*MPL-(?:2\.0(?:-no-copyleft-exception)?|1\.[01]))",
    re.IGNORECASE,
)
# A label after which the next lines list names alone (MPL-1.1's
# "Contributor(s):" and the names below it).
_RE_LIST_LABEL = re.compile(
    r"(?a:(?:Original\s+|Main\s+)?(?:Authors?|Contributors?(?:\s*\(s\))?"
    r"|Maintainers?)\s*:)",
    re.IGNORECASE,
)
# A label naming a work, not people.
_RE_WORK_LABEL = re.compile(
    r"(?a:This\s+file\s+is\s+(?:a\s+)?part\s+of|The\s+Original\s+Code\s+is)",
    re.IGNORECASE,
)
# A particle of a name ("van", "de", "von"): no capital, still a name.
# fmt: off
_PARTICLES: Final = frozenset({
    "van", "von", "der", "den", "de", "del", "della", "da", "di", "du", "la", "le",
    "dos", "das", "bin", "ibn", "al", "y", "zu", "ter", "ten",
})
# fmt: on
# Words in capitals that name no one: a grant or a denial in title case
# ("No Rights Reserved", "Free To Use", "Also Available As").
# fmt: off
_NO_NAMES: Final = frozenset({
    "No", "Not", "Free", "To", "Use", "Also", "Available", "As", "Or", "If", "You",
    "Any", "See", "Same", "Dual", "Two", "Rights", "Reserved", "Public",
})
# fmt: on
# The longest word of a name in a script without capitals (a Japanese name
# of four characters): a
# longer run is a sentence without spaces.
_MAX_CASELESS: Final = 4
# The interpreter line at the top of a script: a path and at most two words
# ("#!/usr/bin/env python3 -u").
_RE_INTERPRETER = re.compile(r"#![ \t]*/[\w./-]+(?:[ \t]+[\w./=-]+){0,2}[ \t]*")
# "All rights reserved" at the end of a line of names.
_RE_RESERVED = re.compile(r"(?a:[.,;]?\s*All\s+rights\s+reserved\.?)$", re.IGNORECASE)
# The words of one name ("Software in the Public Interest, Inc.").
_MAX_NAME_WORDS: Final = 6


def _one_script(word: str) -> bool:
    """*word* is not Latin letters mixed with others (a Cyrillic "i",
    U+0456, in "licensed")."""
    letters = [c for c in word if c.isalpha() and not c.isascii()]
    if not letters or not any(c.isascii() and c.isalpha() for c in word):
        return True
    return all(unicodedata.name(c, "").startswith("LATIN") for c in letters)


def _name_word(word: str) -> bool:
    """Whether *word* can be a word of a person's name: a capital first
    ("Jane", "O'Brien", a Cyrillic "Ivan"), a short word of a script without
    capitals, or a particle; "or", "also", a Cyrillic "also" are no names."""
    first = word[0]
    if first.isupper():
        return word not in _NO_NAMES
    if first.islower():
        return word in _PARTICLES
    return len(word) <= _MAX_CASELESS


def _names(text: str, people: bool = True) -> tuple[bool, bool]:
    """Whether *text* is a list of names, and whether it has an address.
    Names of *people* start with a capital; the name of a project or of the
    original code need not ("the LibreOffice project", "mozilla.org code"),
    but it is one name: no separator."""
    at = words = 0
    address = False
    while at < len(text):
        item = _RE_NAME_ITEM.match(text, at)
        if item is None or item.end() == at:
            return text[at:].strip() == "", address
        at = item.end()
        if item["separator"]:
            if not people:
                return False, address
            words = 0
        elif item["word"]:
            words += 1
            if (
                words > _MAX_NAME_WORDS
                or not _one_script(item["word"])
                or (people and not _name_word(item["word"]))
            ):
                return False, address
        address = address or bool(item["address"])
    return True, address


# MPL-1.1's frame of a licence block, and the frame of certifi's notice:
# the words found first, their stars checked beside them (a pattern starting
# with the stars restarts at each star of a long run).
_RE_BEGIN = re.compile(r"(?a:BEGIN[ \t]+LICENSE[ \t]+BLOCK)")
_RE_END = re.compile(r"(?a:END[ \t]+LICENSE[ \t]+BLOCK)")
_STARS: Final = "***"
# A line of source code: a statement's end, a brace, or a line that starts
# with a keyword of a declaration or an import.
_RE_CODE = re.compile(
    r".*[;{}][ \t]*$|[ \t]*(?a:#include|#define|import|from|def|class|function"
    r"|package|using|var|let|const|public|static|int|void)\b"
    # Markup, a key and its value (YAML, a Makefile target), a tabbed line,
    # an assignment, a call.
    r"|.*<[A-Za-z/!]|[ \t]*[\w.-]+:(?:[ \t]|$)|\t"
    r"|[ \t]*[\w.\[\]]+[ \t]*[-+*/%]?=(?!=)|.*\w\([^()]*\)[ \t]*$"
)
# Words beside a frame that speak of a licence, in any case: a grant, a
# disclaimer, or the head of an ID or a short name.
_RE_BESIDE = re.compile(
    r"(?a:licen[cs]|lizen|copyright|permi[st]|grant|warrant|condition|terms"
    r"|distribut|freely|domain|propriet|\bfree\b|any\s+purpose|\bunder\b|copyleft"
    r"|\b(?:[al]?gpl\w*|mit|isc|bsd\w*|wtfpl|eupl|upl|expat|zlib|x11|cc0|cc-\w+"
    r"|cddl|epl|ofl|psf|ncsa|w3c|mpl|beerware|unlicense|artistic|sleepycat"
    r"|boost|openssl|cecill\w*|lppl|sil|creative\s+commons|cc\s+by"
    # Apache's licence, not its web server ("Apache+mod_ssl", certifi's).
    r"|apache\s+(?:two|v?\d|software|style)"
    r"|open\s+font)\b"
    # A name and its version ("Open Font 1.1").
    r"|[A-Za-z]\s+v?\d+\.\d)",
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


def _line_start(text: str, at: int) -> int:
    """The offset of the start of the line of *at* in *text*."""
    return text.rfind("\n", 0, at) + 1


def _line_end(text: str, at: int) -> int:
    """The offset of the end of the line of *at* in *text*, its break kept."""
    end = text.find("\n", at)
    return len(text) if end < 0 else end + 1


def _block(text: str, start: int, end: int) -> tuple[int, int]:
    """The offsets of the comment block round *start* to *end* of *text*,
    whole lines: the block comment they are in, else the run of line
    comments with the mark of the first line, else their paragraph."""
    opened = _open_comment(text, start)
    if opened is not None:
        close = text.find(opened[1], end)
        last = len(text) if close < 0 else close + len(opened[1])
        return _line_start(text, opened[0]), _line_end(text, last)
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
    offset = sum(len(line) + 1 for line in lines[:first])
    return offset, offset + sum(len(line) + 1 for line in lines[first : last + 1])


def _frame(text: str, start: int, end: int) -> tuple[int, int] | None:
    """The offsets of the lines of a licence block framed round *start* to
    *end* of *text* ("***** BEGIN LICENSE BLOCK *****" to its END line), or
    None."""
    begin = None
    for words in _RE_BEGIN.finditer(text, 0, start):
        begin = words if _framed(text, words) else begin
    close = next((w for w in _RE_END.finditer(text, end) if _framed(text, w)), None)
    if begin is None or close is None:
        return None
    return _line_start(text, begin.start()), _line_end(text, close.end())


def _framed(text: str, words: re.Match[str]) -> bool:
    """Whether stars stand on both sides of *words* in *text*, only spaces
    between."""
    before = text[max(0, words.start() - _MAX_LINE) : words.start()]
    after = text[words.end() : words.end() + _MAX_LINE]
    return before.rstrip(" \t").endswith(_STARS) and after.lstrip(" \t").startswith(
        _STARS
    )


def _no_code(text: str) -> bool:
    """Whether no line of *text* is source code or a comment of it."""
    return not any(
        _RE_CODE.match(line) or _RE_LINE_MARK.match(line) for line in text.split("\n")
    )


def _kept_lines(lines: list[str]) -> bool:
    """Whether each of *lines*, without its marks, is one a notice header
    carries: a fixed line, a label and a list of names, or, after a label of
    names or with an address, a list of names alone (a list of
    contributors)."""
    listing = False
    for words in lines:
        if not words or _RE_MPL_LINE.fullmatch(words):
            continue
        if (
            len(words) > _MAX_LINE
            or _RE_LICENCE_WORD.search(words)
            or _RE_ID_WORD.search(words)
        ):
            return False
        if _RE_FIXED.fullmatch(words):
            continue
        label = _RE_LABEL.match(words)
        names, address = _names(
            words[label.end() :] if label else words,
            people=not (label and _RE_WORK_LABEL.match(words)),
        )
        if not names or not (label or address or listing):
            return False
        # Only a contributors label goes on to the next lines; any other
        # line ends the list but where it lists names itself.
        if label:
            listing = bool(_RE_LIST_LABEL.match(words))
    return True


def _line_words(line: str) -> str:
    """The words of *line*: its marks taken off, and a short line's "All
    rights reserved" (a long line is no header line; no pattern runs on it)."""
    words = line.strip(_MARKS)
    if len(words) > _MAX_LINE or _RE_FIXED.fullmatch(words):
        return words
    return _RE_RESERVED.sub("", words)


def notice_alone(text: str, start: int, end: int) -> bool:
    """Whether *text* is the notice at *start* to *end* of it and lines a
    notice header is known to carry, and nothing else: its comment block is
    the whole input, or its frame is in a licence file with no code (the
    caller reads the words beside a frame). A notice in a source file is no
    answer: any comment of it can state another licence in words no list
    knows."""
    frame = _frame(text, start, end)
    if frame is not None:
        top, bottom = frame
        beside = text[:top] + text[bottom:]
        if not beside.isascii() or not _no_code(beside) or _RE_BESIDE.search(beside):
            return False
    else:
        top, bottom = _block(text, start, end)
        if text[:top].strip() or text[bottom:].strip():
            return False
    lines = text[top:bottom].split("\n")
    if top == 0 and _RE_INTERPRETER.fullmatch(lines[0][:_MAX_LINE]):
        lines = lines[1:]  # the interpreter line
    words = "\n".join(_line_words(line) for line in lines)
    rest = _RE_WRAPPED_IS.sub(" ", _RE_NOTICE.sub("\n", words))
    return _kept_lines(rest.split("\n"))
