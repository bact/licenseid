# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The comments a source file opens with, apart from its code (roadmap item
91): a choice of licences stated in a header is read there alone
(``licenseid.choicematch``). To the readers of prose the code after it
is one more thing the input says, as the next entry of a list of licences
is. A pure reader: standard library only.
"""

import re
from collections.abc import Iterator
from typing import Final

__all__ = ["MAX_COMMENTS", "opening_comments"]

#: How many comments are read: a linter's or an editor's line may come before
#: the header.
MAX_COMMENTS: Final = 4

# What may come before the header or between comments: a blank line, a "#!" or
# a "# coding:" line, the opening tag of PHP or XML, "use strict" and the guard
# of a C header file.
_RE_BEFORE: Final = re.compile(
    r"(?:[ \t]*(?:#![^\n]*|#[^\n]{0,40}?coding[:=][^\n]*"
    r"|<\?(?:php|xml)\b[^\n]*|[\"']use strict[\"'];?[ \t\r]*"
    r"|#[ \t]*(?:ifndef|define|pragma)\b[^\n]*|\r?)\n)*"
)
# One comment: a block, a docstring, or a run of line comments of one mark.
# "#" needs two lines and white space after it: a heading of Markdown is one
# line, and "#include" is code.
_RE_COMMENT: Final = re.compile(
    r"[ \t]*(?:/\*.*?\*/|<!--.*?-->|\"\"\".*?\"\"\"|'''.*?'''"
    r"|(?://[^\n]*(?:\n[ \t]*|\Z))+"
    r"|(?:#+(?:[ \t][^\n]*)?(?:\n[ \t]*|\Z)){2,}"
    r"|(?:--[^\n]*(?:\n[ \t]*|\Z))+"
    r"|(?:;[^\n]*(?:\n[ \t]*|\Z))+"
    r"|(?:%[^\n]*(?:\n[ \t]*|\Z))+)",
    re.DOTALL,
)

# The marks of a comment that the readers of prose (``choicelines.MARKS``) do
# not know, or take for the end of a sentence ("/*!"): those that open a line,
# a docstring's and HTML's.
_RE_OTHER_MARKS: Final = re.compile(
    r"^[ \t]*(?:--+|;+|%+|/[*/]+!)|\"\"\"|'''|<!--|-->", re.MULTILINE
)


def opening_comments(text: str) -> Iterator[tuple[str, str]]:
    """Each comment *text* opens with, up to :data:`MAX_COMMENTS`, and the rest
    of *text* around it. The comment has "#" for each mark the readers of
    prose do not know."""
    at = 0
    for _ in range(MAX_COMMENTS):
        before = _RE_BEFORE.match(text, at)
        start = before.end() if before else at
        comment = _RE_COMMENT.match(text, start)
        if comment is None:
            return
        at = comment.end()
        yield _RE_OTHER_MARKS.sub("#", comment[0]), f"{text[:start]}\n{text[at:]}"
