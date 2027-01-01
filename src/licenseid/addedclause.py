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
they stand in many files whose licence has nothing added. Standard library
only.
"""

import re
from typing import Final

# What may stand between two words of a name: white space, a line break with its
# comment mark, emphasis, quote marks, a dash, an HTML tag ("<b>Commons</b>
# Clause"); no mark that ends a phrase ("for the commons. Clause 3"). Each
# character fits one branch and the gap is bounded: linear on any input.
_GAP: Final = r"(?:<[^<>]{0,20}>|&nbsp;|[\r\n][ \t]{0,8};|[^\w.,:;!?<&]|_){0,40}"
# The second form is "Common Clause" and "Common's Clause", as some write it.
# "A common clause", "in common" and "common clauses" are plain English, and
# "common_clause" or "common/clause.h" is code.
_ADDED_CLAUSE: Final = re.compile(
    rf"(?<![a-z])(?:(creative{_GAP})?commons{_GAP}clause"
    r"|(?<!\ba\s)(?<!\bin\s)common(?:['\u2019]s)?[\s*#-]{1,12}clause(?![a-z]))",
    re.IGNORECASE,
)


def names_added_clause(text: str) -> bool:
    """Whether *text*, as written, names the Commons Clause, anywhere; not a
    Creative Commons clause."""
    return any(name[1] is None for name in _ADDED_CLAUSE.finditer(text))
