# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The one reader of a question mark about a licence (``MIT?``, ``MIT (?)``).

It says that the author is not sure, so ``resolve()`` refuses the value, and
the readers of a tag, a field, a sentence and a short value ask here. Only a
mark right after the licence counts: of 19,533 real texts none has one, and
some ask about something else ("What license? MIT"). A GNU or MPL notice does
not ask. Another mark after a tag's licence (``MIT...``, ``MIT -->``) says
nothing of the kind and keeps its answer.
"""

import re
from collections.abc import Iterator
from typing import Final

from licenseid.classify import grant_spans
from licenseid.dropguard import without_name_tail
from licenseid.identifiers import leading_expression, qualify_trailing_grant

#: A question mark that asks: not the "?>" that closes an XML or PHP tag, nor
#: the query of a web address ("/?id=1").
_ASKING: Final = r"[?\uff1f]+(?![\w>?\uff1f])"
# Nor "<?" of code. A run starts at its first mark, so that it is read once.
_RE_QUESTION: Final = re.compile(rf"(?<![<?\uff1f]){_ASKING}", re.ASCII)
# What may stand between a licence and the question mark about it: the words
# that end its name ("only license", "(MIT)"), then quote marks, brackets,
# white space on the line, "!" and "*".
_RE_ASKED: Final = re.compile(
    r"(?:[ \t]+(?:only|licen[sc]e|version)\b){0,2}(?:[ \t]*\([\w.-]+\))?"
    r"(?:(?![\r\n])[\s()\[\]{}\"'`!*\u200b\u2018-\u201d])*" + _ASKING,
    re.IGNORECASE,
)


def has_question(text: str) -> bool:
    """Whether *text* holds a question mark that asks (``MIT?``, no ``?>``)."""
    return _RE_QUESTION.search(text) is not None


def before_questions(text: str) -> Iterator[list[str]]:
    """The words on the line of *text* before each question mark that asks,
    without the marks round them (``(MIT) (?)``: ``MIT``)."""
    for mark in _RE_QUESTION.finditer(text):
        line = text[: mark.start()].splitlines()[-1:]
        bare = (word.strip("()[]{}\"'`!*") for word in "".join(line).split())
        yield [word for word in bare if word]


def questioned(text: str, end: int) -> bool:
    """Whether a question mark doubts the licence that ends at *end* of
    *text* (``MIT?``, ``MIT (?)``, ``GPL-2.0 only?``). Its author is not sure,
    so it declares nothing, as ``resolve()`` reads it; a later question
    (``MIT # why not BSD?``) is about something else."""
    return _RE_ASKED.match(text, end) is not None


def undoubted_expression(value: str) -> str:
    """:func:`leading_expression` of *value*, a tag's or a field's; ``""``
    where a question mark doubts it (``MIT?``, ``GPL-2.0 or later ?``), which
    ``resolve()`` refuses, so it declares nothing."""
    leading = leading_expression(value)
    asked = questioned(value, len(leading))
    if not asked and qualify_trailing_grant(leading, value) != leading:
        ends = grant_spans(value)[1][:1]  # past the grant that ended it
        asked = any(questioned(value, end) for end in ends)
    return "" if asked else leading


def undoubted_name(value: str) -> str:
    """*value* as a name to look up (``without_name_tail``); ``""`` with a
    question mark (``MIT License?``), which the lookup would drop."""
    return "" if has_question(value) else without_name_tail(value)
