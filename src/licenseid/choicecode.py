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

# A linter's or an editor's line ("eslint-env browser", "global $, jQuery").
_TOOL: Final = (
    r"(?:eslint|jshint|jslint|@flow|@ts-|vim:|-\*-"
    r"|(?-i:globals?)[ \t]+[\w$]+[ \t]*(?:[:,]|\*/|$))"
)
# What may come before the header: a blank line, a "#!" or a "# coding:" line,
# the opening tag of PHP or XML, a doctype, "@charset", "use strict", the guard
# of a C header file, and a comment for a linter or an editor. Any other comment
# may say whose the next one is ("In vendor/libfoo:").
_RE_BEFORE: Final = re.compile(
    r"(?:[ \t]*(?:#![^\n]*|#[^\n:=]{0,20}\bcoding[:=][ \t]*[-\w.]+[ \t]*(?:-\*-)?"
    r"|<\?php|<\?xml\b[^\n]*\?>|<!doctype\b[^\n>]*>|@charset\b[^\n;]*;"
    r"|[\"']use strict[\"'];?|#[ \t]*(?:ifndef|define|pragma)\b[^\n]*"
    rf"|/\*[ \t]*{_TOOL}[^\n*]*\*/|//[ \t]*{_TOOL}[^\n]*)?[ \t\r]*\n)*",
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
    r"|\byou (?:may|can) (?:freely )?(?:use|copy|modify|distribut)"
    r"|\bnot (?:be (?:copied|sold|distributed)|covered|free to)\b"
    r"|\b(?:non-?commercial|commercial use\w*)\b|\bpersonal use\b|\binternal use\b"
    r"|\bnotice must\b|\bno longer appl"
    # Licences and their families, as prose names them.
    r"|\b[al]?gpl\b|\b(?:cc[ -]by|creative commons|cc0[ -]|(?-i:OFL)\b"
    r"|open font licen|epl\b|cddl\b|apache ?2|boost (?:software|1)|artistic licen"
    r"|wtfpl\b)",
    re.IGNORECASE | re.ASCII,
)


def header_of(text: str) -> tuple[str, str] | None:
    """The comment *text* opens with and the rest of *text* after it, "#" for
    each mark in them the readers of prose do not know; None where it opens with
    none, or with one past :data:`HEADER_REACH`."""
    before = _RE_BEFORE.match(text)
    comment = _RE_COMMENT.match(text, before.end() if before else 0)
    if comment is None or len(comment[0]) > HEADER_REACH:
        return None
    header, rest = comment[0], text[comment.end() :]
    return _RE_OTHER_MARKS.sub("#", header), _RE_OTHER_MARKS.sub("#", rest)


def states_terms(rest: str) -> bool:
    """Whether *rest*, what comes after a header, holds words of terms
    (:data:`_RE_TERMS`), over any line of a comment."""
    return _RE_TERMS.search(MARKS.sub(" ", rest)) is not None
