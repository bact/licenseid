# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The section of the lists page on licence families
(``licenseid.trovefamilies``)."""

from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from typing import Final

from licenseid.trovefamilies import FAMILY_MEMBERS
from licenseid.trovenames import TROVE_NAMES
from tools.lists_page import evidence

FAMILY_TEXT: Final = """\
## Licence families

The members of a family that a trove classifier names without naming one
licence: `licenseid.trovefamilies.FAMILY_MEMBERS`, read by `family_of()` and
`in_family()` (see [the Python API](python-api.md#licence-families)), never by
`resolve()`. A classifier the table above reads as one licence is the family
of that licence alone. A member is the stem of an ID: its `+` form, and the
`-only` and `-or-later` forms of a GNU licence, are in the family too (a
`GFDL` invariants stem only in those forms). A classifier in neither
table, and every family no classifier names (Creative Commons, EUPL,
CeCILL), has no members. Projects counts the values that are the classifier
or its name alone.
"""


Table = Callable[[Sequence[str], Iterable[Sequence[object]]], str]


def families(counts: Counter[str], table: Table) -> str:
    """The section, with the projects of each classifier from *counts* and
    the table builder *table* of ``render``."""
    rows = [
        (
            f"`{_path(name)}`",
            ", ".join(f"`{member}`" for member in members),
            evidence.FAMILY_SOURCES[name],
            f"{counts[name]:,}" if counts.get(name) else "—",
        )
        for name, members in sorted(
            FAMILY_MEMBERS.items(), key=lambda kv: kv[0].casefold()
        )
    ]
    headers = ["Classifier", "Members", "Source", "Projects"]
    return FAMILY_TEXT + "\n" + table(headers, rows)


def _path(name: str) -> str:
    entry = TROVE_NAMES[name]
    return f"License :: OSI Approved :: {name}" if entry.osi else f"License :: {name}"
