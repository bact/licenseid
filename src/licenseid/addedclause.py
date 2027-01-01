# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The one reader of a named clause added to a licence: the Commons Clause
(<https://commonsclause.com/>), which takes away the right to sell.

A licence with it is not that licence, and SPDX has no ID for it, so an input
that names it gets no answer from its free text (``REASON=added clause``). A
name is enough, whatever is said of it: a licence file may give the title ("MIT
+ Commons Clause") over its own wording, and "without the Commons Clause"
also stands in "not to be used without the Commons Clause". Of 19,533 ordinary
files none names it. Not a list of restricting phrases ("may not", "not for"):
they stand in many files whose licence has nothing added.

``CLAUSES`` of a ``detect()`` result, and ``clause`` of a run of ``compare()``,
name a clause only where its whole text is held (:func:`clause_spans`).
"""

import functools
import re
from collections.abc import Sequence
from typing import Final

from licenseid.normalize import normalize_text
from licenseid.types import InternalMatch, RawMatch

# What may stand between two words of a name: white space, a line break with its
# comment mark, emphasis, quote marks, a dash, an HTML tag ("<b>Commons</b>
# Clause"); no mark that ends a phrase ("the commons. Clause 3"). Any text fits
# these branches in one way at most, and each use is bounded: else a run of "//"
# lines takes exponential time. So only the branch added to them reads a "/".
_MARK: Final = r"<[^<>]{0,60}>|&(?:nbsp|#\d{1,4});|[\r\n][ \t]{0,8};|[^\w.,:;!?<&(/]"
_GAP: Final = rf"(?:{_MARK}|[_/]){{0,40}}"
# "Common Clause" and "Common's Clause", as some write it. "In common, clause 3"
# is plain English, "common_clause" and "common/clause.h" code, so a "/" stands
# only in a comment mark. It may end in "s", a version or "License".
_COMMON: Final = (
    rf"(?<!\bin\s)common(?:['\u2019 ]?s)?(?:{_MARK}|[\r\n][ \t]{{0,8}}//){{0,40}}"
    r"clause(?![a-km-rt-uw-z])"
)
_ADDED_CLAUSE: Final = re.compile(
    rf"(?<![a-z])(creative{_GAP})?(?:commons{_GAP}clause|{_COMMON})", re.IGNORECASE
)


def names_added_clause(text: str) -> bool:
    """Whether *text*, as written, names the Commons Clause, anywhere; not a
    Creative Commons clause."""
    return any(name[1] is None for name in _ADDED_CLAUSE.finditer(text))


#: The name of the clause, our own: SPDX has none, so it is never part of an
#: expression.
COMMONS_CLAUSE: Final = "Commons-Clause-1.0"
# Its text (<https://commonsclause.com/>) but the first sentence, where some
# files name their company for "the Licensor". 40 of the 42 real files that give
# the text hold these very words; the others have words of their own in them.
_COMMONS_CLAUSE_TEXT: Final = """
Without limiting other conditions in the License, the grant of rights under the
License will not include, and the License does not grant to you, the right to
Sell the Software.

For purposes of the foregoing, "Sell" means practicing any or all of the rights
granted to you under the License to provide to third parties, for a fee or other
consideration (including without limitation fees for hosting or consulting/
support services related to the Software), a product or service whose value
derives, entirely or substantially, from the functionality of the Software. Any
license notice or attribution required by the License must also include this
Commons Clause License Condition notice.
"""


@functools.cache
def _clause_words() -> str:
    return _spaced(normalize_text(_COMMONS_CLAUSE_TEXT).split())


def _spaced(words: Sequence[str]) -> str:
    return f" {' '.join(words)} "


def clause_spans(words: Sequence[str]) -> list[tuple[int, int]]:
    """Where the normalised *words* hold the whole text of the clause,
    unchanged: the range of words of each copy."""
    clause, text = _clause_words(), _spaced(words)
    spans, at, word = [], 0, 0
    while (found := text.find(clause, at)) >= 0:
        word += text.count(" ", at, found)
        spans.append((word, word + clause.count(" ") - 1))
        at, word = found + 1, word + 1
    return spans


def held_clauses(text: str) -> list[str] | None:
    """The clauses whose whole text *text*, as written, holds: ``CLAUSES`` of
    its record, None for none. Its text names the clause: one that
    :func:`names_added_clause` does not find is not looked for."""
    if not names_added_clause(text):
        return None
    return [COMMONS_CLAUSE] if clause_spans(normalize_text(text).split()) else None


def with_clauses(
    text: str, results: Sequence[RawMatch | InternalMatch]
) -> Sequence[RawMatch | InternalMatch]:
    """*results*, each given the clauses the input *text* holds whole: a fact
    about the input, as ``exceptiontexts.with_exceptions`` gives."""
    if results and (held := held_clauses(text)):
        for match in results:
            match["clauses"] = held
    return results
