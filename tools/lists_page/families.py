# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The section of the lists page on licence families
(``licenseid.trovefamilies``)."""

import textwrap
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from typing import Final

from licenseid.familyrows import FAMILIES, TEXT_VARIANTS, Family
from licenseid.trovenames import TROVE_NAMES
from tools.lists_page import evidence

FAMILY_TEXT: Final = """\
## Licence families

The rows of `licenseid.familyrows.FAMILIES`, read by `family_of()` and
`in_family()` (see [the Python API](python-api.md#licence-families)), never by
`resolve()`. A family is a line of licences by name and steward; it says
nothing about obligations (`0BSD` asks for no attribution). A licence is a
member when its List name, white space folded, starts with one of the
family's stems, or when the family's steward publishes it; each member is
typed by hand and checked against its List name. A family is named by its
trove classifier (Source `classifier`), where the table above reads it as no
licence or as one version of a GNU line the classifier widens (`v2 or later`
holds 2 and 3, Lesser `v2` holds 2.0 and 2.1), or by the prefix its members'
List names share where no classifier names it (Source `list-prefix`). Any
other classifier the table above reads as one licence is the family of that
licence alone, and one it reads as no licence has no members. A member is
the stem of an ID: its `+` form, and the `-only` and `-or-later` forms of a
GNU licence, are in the family too (a `GFDL` invariants stem only in those
forms), but a GNU licence that states no "or later" (its `-only` form, or
the bare deprecated ID, which stands for both its twins) is in no "or later"
classifier. A licence `WITH` an exception, and a deprecated GPL ID with an
exception, are in the families of the licence. Projects counts the values
that are the classifier or its name alone; it is evidence, not the gate.
"""


Table = Callable[[Sequence[str], Iterable[Sequence[object]]], str]


def families(counts: Counter[str], table: Table) -> str:
    """The section, with the projects of each classifier from *counts* and
    the table builder *table* of ``render``."""
    rows = [
        (
            f"`{_path(name)}`",
            row.source,
            ", ".join(f"`{stem}`" for stem in row.stems),
            _members(row),
            evidence.FAMILY_SOURCES[name],
            f"{counts[name]:,}" if counts.get(name) else "—",
        )
        for name, row in sorted(FAMILIES.items(), key=lambda kv: kv[0].casefold())
    ]
    headers = ["Family", "Source", "Stems", "Members", "Evidence", "Projects"]
    return FAMILY_TEXT + _text_variants() + "\n" + table(headers, rows)


def _text_variants() -> str:
    """The paragraph of ``familyrows.TEXT_VARIANTS``."""
    pairs = ", ".join(
        f"`{variant}` (`{licence}`)" for variant, licence in TEXT_VARIANTS.items()
    )
    paragraph = (
        "A variant that shares its text and its List page with another licence"
        f" is neither held nor refused by a family of that licence: {pairs}."
        " `family_of()` gives it no family (`()`), and for such a pair"
        " `in_family()` gives `None`, whose reading is left to the caller."
    )
    return "\n" + textwrap.fill(paragraph, width=80, break_on_hyphens=False) + "\n"


def _members(row: Family) -> str:
    return ", ".join(
        f"`{member}`" + (" (steward)" if member in row.by_steward else "")
        for member in row.members
    )


def _path(name: str) -> str:
    entry = TROVE_NAMES.get(name)
    if entry is None:
        return name
    return f"License :: OSI Approved :: {name}" if entry.osi else f"License :: {name}"
