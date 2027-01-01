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

# In any case, in raw or normalised words, over a line break and its comment
# mark too: "Commons-Clause", "**Commons Clause**", "CommonsClauseV1", "Common's
# Clause", "commonsclause.com". Not a Creative Commons clause, nor "in common.
# Clause 3". The gap is bounded: linear on any input.
_ADDED_CLAUSE: Final = re.compile(
    r"(?<![a-z])(?<!creative\s)common(?:['\u2019 ]?s)?[\s_*#/>|-]{0,12}"
    r"clause(?![a-rt-uw-z])",
    re.IGNORECASE | re.ASCII,
)


def names_added_clause(text: str) -> bool:
    """Whether *text* names the Commons Clause, anywhere."""
    return _ADDED_CLAUSE.search(text) is not None
