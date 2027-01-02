# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The header of a source file, the comment it opens with, apart from its code
(roadmap item 91): a choice of licences stated there is read there alone
(``licenseid.choicematch``). To the readers of prose the code after it is one
more thing the input says, as the next entry of a list of licences is. A pure
reader: standard library only.
"""

import re
from typing import Final

from licenseid.choicelines import MARKS

__all__ = ["HEADER_REACH", "first_line_of", "header_of", "states_terms", "words_after"]

#: How long a header is read: no real one with a choice comes near it.
HEADER_REACH: Final = 10_000

# A linter's or an editor's line ("eslint-env browser", "global $, jQuery"),
# up to the end of its comment.
_TOOL: Final = (
    r"[ \t]*(?:eslint|jshint|jslint|@flow|@ts-|vim:|-\*-"
    r"|(?-i:globals?)[ \t]+[\w$]+[ \t]*(?:[:,\n]|\*/))"
)
# What may come before the header: a blank line, a "#!" or a "# coding:" line,
# the opening tag of PHP or XML, a doctype, "@charset", "use strict", the guard
# of a C header file, and a comment for a linter or an editor. Any other comment
# may say whose the next one is ("In vendor/libfoo:").
# Each run of white space has one place to match, so a long one costs one pass.
_RE_BEFORE: Final = re.compile(
    # Up to the end of the line.
    r"(?:[ \t]*(?:#!|#[ \t]*(?:ifndef|define|pragma)\b"
    rf"|//(?={_TOOL}))[^\n]*\n"
    # A closed form, and nothing after it on its line.
    r"|[ \t]*(?:#[^\n]{0,40}?coding[:=][ \t]*[-\w.]+(?:[ \t]*-\*-)?(?:[ \t]*[#:])?"
    r"|<\?php(?:[ \t]+declare\([^\n)]*\);)?|<\?xml\b[^\n]*\?>|<!doctype\b[^\n>]*>"
    r"|@charset\b[^\n;]*;|[\"']use strict[\"'];?"
    rf"|/\*(?={_TOOL})(?:(?!\*/)[^\n])*\*/)[ \t\r]*\n"
    r"|[ \t\r]*\n)*",
    re.IGNORECASE | re.ASCII,
)
# One comment: blocks with no blank line between them (a box, one block a line),
# a docstring, or line comments of one mark, over blank lines too: a term may
# stand in the next paragraph. "#" needs two lines and white space after it: a
# heading of Markdown is one line, and "#include" is code.
_RE_COMMENT: Final = re.compile(
    r"[ \t]*(?:/\*.*?\*/(?:[ \t\r]*(?:\n[ \t]*)?/\*.*?\*/)*"
    r"|<!--.*?-->|\"\"\".*?\"\"\"|'''.*?'''"
    r"|(?://[^\n]*(?:\n\s*|\Z))+"
    r"|(?:#+(?:[ \t][^\n]*|\r)?(?:\n\s*|\Z)){2,}"
    r"|(?:--[^\n]*(?:\n\s*|\Z))+"
    r"|(?:;[^\n]*(?:\n\s*|\Z))+"
    r"|(?:%[^\n]*(?:\n\s*|\Z))+)",
    re.DOTALL,
)

# One line of "#", no longer than a header may be.
_RE_HASH_LINE: Final = re.compile(rf"[ \t]*#+[ \t][^\n]{{1,{HEADER_REACH}}}(?=\n|\Z)")

# The marks of a comment that the readers of prose (``choicelines.MARKS``) do
# not know, or take for the end of a sentence ("/*!"): those that open a line,
# a docstring's and HTML's.
_RE_OTHER_MARKS: Final = re.compile(
    r"^[ \t]*(?:--+|;+|%+|/[*/]+!)|\"\"\"|'''|<!--|-->", re.MULTILINE
)

# Words of terms that name no licence, in a file bundled after the header or a
# part copied from another work ("Permission to use, copy", "All Rights
# Reserved"), or that take something out of the choice ("may not be copied").
# None is a word of ordinary code ("null is not permitted", "third-party
# plugins"): those would hide a choice for nothing.
_RE_TERMS: Final = re.compile(
    r"\ball rights reserved\b|\bconfidential\b|\bwarrant(?:y|ies)\b"
    r"|\bpermission is (?:hereby )?(?:granted|given)\b"
    r"|\bpermission to (?:use|copy|modify|distribut)|\bredistribut"
    r"|\bwithout (?:\w+ )?permission\b|\bsame terms\b|\bfree software\b"
    r"|\bfree(?:ly)? (?:available|distribut|to use|for (?:\w+ )?use)"
    r"|\bfreely (?:used|copied|transmitted|modified)\b|\bused freely\b"
    r"|\b(?:is|are) permitted (?:in any medium|as long as|provided)\b"
    r"|\byou (?:may|can) (?:freely )?(?:use|copy|modify|distribut)"
    r"|\bnot (?:be (?:copied|sold|distributed)|covered|free to)\b"
    r"|\b(?:non-?commercial|commercial use\w*)\b|\bpersonal use\b|\binternal use\b"
    r"|\bnotice must\b|\bno longer appl|\b(?:free|share)ware\b|\bclosed[ -]source\b"
    r"|\btrade secrets?\b|\b(?:do|may) not distribute\b"
    r"|\bfor (?:evaluation|research) (?:only|use|purposes)\b"
    # Licences and their families, as prose names them.
    r"|\b[al]?gpl\b|\b(?:cc[ -]by|creative commons|cc0[ -]|(?-i:OFL)\b"
    r"|open font licen|epl(?:v?\d|\b)|cddl\b|apache ?2|asl ?2"
    r"|mpl ?v?\d|bsd-?[234]\b|ms-pl\b|sspl\b|eupl\b|cecill|boost (?:software|1)"
    r"|artistic licen|wtfpl\b)",
    re.IGNORECASE | re.ASCII,
)


def header_of(text: str) -> tuple[str, int] | None:
    """The comment *text* opens with, "#" for each mark the readers of prose
    do not know, and where the code after it starts; None where it opens with
    none, or with one past :data:`HEADER_REACH`."""
    before = _RE_BEFORE.match(text)
    start = before.end() if before else 0
    # Read no further than a header may be long: a file of nothing but comments
    # costs no more. Lines cut there end at the cut, or one character before it,
    # between the two of a mark ("//").
    stop = start + HEADER_REACH + 2
    comment = _RE_COMMENT.match(text, start, stop)
    if comment is None or comment.end() > start + HEADER_REACH:
        return None
    return _RE_OTHER_MARKS.sub("#", comment[0]), comment.end()


def first_line_of(text: str) -> str | None:
    """The "#" line *text* opens with, or None. In a script it is a header, in
    Markdown a heading, so that a choice read in it alone is no answer."""
    before = _RE_BEFORE.match(text)
    line = _RE_HASH_LINE.match(text, before.end() if before else 0)
    return line[0] if line else None


def words_after(text: str, at: int) -> str:
    """The words of *text* from *at* on, each run of white space and comment
    marks one space, so that a phrase is read over any line of a comment."""
    return MARKS.sub(" ", _RE_OTHER_MARKS.sub("#", text[at:]))


def states_terms(words: str) -> bool:
    """Whether *words* (:func:`words_after` a header) hold words of terms
    (:data:`_RE_TERMS`)."""
    return _RE_TERMS.search(words) is not None
