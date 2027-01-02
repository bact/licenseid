# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The one reader of a question mark about a licence (``MIT?``, ``MIT (?)``).

It says that the author is not sure, so ``resolve()`` refuses the value, and
the readers of a field and a sentence ask here; ``licenseid.ruleread`` asks
for a tag, a manifest's field and a short value. Only a mark right after the
licence counts: of 19,533 real texts none has one, and some ask about
something else ("What license? MIT"). A GNU or MPL notice does
not ask. Another mark after a tag's licence (``MIT...``, ``MIT -->``) says
nothing of the kind and keeps its answer.
"""

import re
from collections.abc import Iterator
from itertools import islice
from typing import Final

#: Question marks that ask: not the "?>" that closes an XML or PHP tag, nor
#: the query of a web address ("/?id=1").
_MARKS: Final = r"[?\uff1f]+(?![\w>?\uff1f])"
# After a space it asks only where no word follows on the line: in "MIT
# License ? 2020 Foo" it is a (c) or a dash in another encoding.
_ASKING: Final = rf"(?:(?<!\s){_MARKS}|{_MARKS}(?![^\w\r\n?\uff1f]*\w))"
# A run is read at its first mark only.
_RE_QUESTION: Final = re.compile(rf"(?<![?\uff1f]){_ASKING}")
# What may stand between a licence and the question mark about it: the words
# that end its name ("only license", "(MIT)"), then quote marks, brackets,
# white space on the line, "!" and "*".
_RE_ASKED: Final = re.compile(
    r"(?:[ \t]+(?:only|licen[sc]e|version)\b){0,2}(?:[ \t]*\([\w.-]+\))?"
    r"(?:(?![\r\n])[\s()\[\]{}\"'`!*\u200b\u2018-\u201d])*" + _ASKING,
    re.IGNORECASE,
)
# The end of a sentence, with the marks that close it ("**Is it MIT?** Yes").
_RE_SENTENCE_END: Final = re.compile(r"([.!?\uff1f][*_\"')\]]*)\s+")
_ROUND: Final = "()[]{}\"'`!*"
#: The marks of a short value looked at: a real one has one or two.
MARKS_READ: Final = 4


def before_questions(text: str) -> Iterator[list[str]]:
    """The words on the line of *text* before each of its first question
    marks that ask, without the marks round them (``(MIT) (?)``: ``MIT``)."""
    for mark in islice(_RE_QUESTION.finditer(text), MARKS_READ):
        line = re.split(r"[\r\n]", text[: mark.start()])[-1]
        yield [bare for word in line.split() if (bare := word.strip(_ROUND))]


def without_questions(text: str) -> str:
    """The sentences and lines of *text* with no question mark that asks."""
    lines = _RE_SENTENCE_END.sub(r"\1\n", text).splitlines()
    return "\n".join(line for line in lines if not _RE_QUESTION.search(line))


def questioned(text: str, end: int) -> bool:
    """Whether a question mark doubts the licence that ends at *end* of
    *text* (``MIT?``, ``MIT (?)``, ``GPL-2.0 only?``). Its author is not sure,
    so it declares nothing, as ``resolve()`` reads it; a later question
    (``MIT # why not BSD?``) is about something else."""
    return _RE_ASKED.match(text, end) is not None
