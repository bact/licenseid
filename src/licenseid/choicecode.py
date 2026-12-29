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

__all__ = ["HEADER_REACH", "header_of", "states_terms"]

#: How long a header is read: no real one with a choice comes near it.
HEADER_REACH: Final = 10_000

# What may come before the header: a blank line, a "#!" or a "# coding:" line,
# the opening tag of PHP or XML, a doctype, "@charset", "use strict", the guard
# of a C header file, and a comment for a linter or an editor. Any other comment
# may say whose the next one is ("In vendor/libfoo:").
_RE_BEFORE: Final = re.compile(
    r"(?:[ \t]*(?:#![^\n]*|#[^\n]{0,40}?coding[:=][^\n]*"
    r"|<\?(?:php|xml)\b[^\n]*|<!doctype\b[^\n]*|@charset\b[^\n]*"
    r"|[\"']use strict[\"'];?[ \t\r]*|#[ \t]*(?:ifndef|define|pragma)\b[^\n]*"
    r"|(?:/\*|//)[ \t]*(?:eslint|jshint|jslint|globals?\b|@flow|@ts-|vim:|-\*-)"
    r"[^\n]*|\r?)\n)*",
    re.IGNORECASE | re.ASCII,
)
# One comment: blocks with no blank line between them (a box, one block a line),
# a docstring, or line comments of one mark, over blank lines too: a term may
# stand in the next paragraph. "#" needs two lines and white space after it: a
# heading of Markdown is one line, and "#include" is code.
_RE_COMMENT: Final = re.compile(
    r"[ \t]*(?:/\*.*?\*/(?:[ \t\r]*\n?[ \t]*/\*.*?\*/)*"
    r"|<!--.*?-->|\"\"\".*?\"\"\"|'''.*?'''"
    r"|(?://[^\n]*(?:\n\s*|\Z))+"
    r"|(?:#+(?:[ \t][^\n]*|\r)?(?:\n\s*|\Z)){2,}"
    r"|(?:--[^\n]*(?:\n\s*|\Z))+"
    r"|(?:;[^\n]*(?:\n\s*|\Z))+"
    r"|(?:%[^\n]*(?:\n\s*|\Z))+)",
    re.DOTALL,
)

# The marks of a comment that the readers of prose (``choicelines.MARKS``) do
# not know, or take for the end of a sentence ("/*!"): those that open a line,
# a docstring's and HTML's.
_RE_OTHER_MARKS: Final = re.compile(
    r"^[ \t]*(?:--+|;+|%+|/[*/]+!)|\"\"\"|'''|<!--|-->", re.MULTILINE
)

# Words of a permission or a condition that name no licence, as the notice of a
# file bundled after the header holds them ("Permission to use, copy", "under
# the same terms as Perl itself"), or a sentence that takes something out of the
# choice ("The icons may not be copied.").
_RE_TERMS: Final = re.compile(
    r"\bpermission (?:is|to)\b|\bpermitted\b|\bredistribut|\bsame terms\b"
    r"|\bwithout (?:\w+ )?permission\b|\bpersonal use\b|\bno longer appl"
    r"|\bfree software\b|\bfreely\b|\bnot (?:be (?:copied|used|sold)|covered"
    r"|free to)\b|\bcommercial(?:ly)?\b|\binternal use\b|\bthird[ -]party\b"
    # The families of licences, as prose names them.
    r"|\b(?:cc[ -]by|creative commons|cc0[ -]|ofl\b|open font|epl\b|cddl\b"
    r"|apache ?2|boost (?:software|1)|artistic|wtfpl\b)",
    re.IGNORECASE | re.ASCII,
)


def header_of(text: str) -> tuple[str, str] | None:
    """The comment *text* opens with, "#" for each mark the readers of prose
    do not know, and the rest of *text* after it; None where it opens with
    none, or with one past :data:`HEADER_REACH`."""
    before = _RE_BEFORE.match(text)
    comment = _RE_COMMENT.match(text, before.end() if before else 0)
    if comment is None or len(comment[0]) > HEADER_REACH:
        return None
    return _RE_OTHER_MARKS.sub("#", comment[0]), text[comment.end() :]


def states_terms(rest: str) -> bool:
    """Whether *rest*, what comes after a header, holds words of terms
    (:data:`_RE_TERMS`), over any line of a comment."""
    return _RE_TERMS.search(MARKS.sub(" ", rest)) is not None
