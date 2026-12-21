# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Inputs and List names the tests of a stated choice of licences share
(``test_choice_notice``, ``test_choice_offer``)."""

from licenseid.choiceanswer import Held

GPL = "GNU General Public License"

# The kernel's: "a choice of one of two licenses ... or the BSD license below".
KERNEL = (
    "This software is available to you under a choice of one of two\n"
    " * licenses.  You may choose to be licensed under the terms of the "
    f"{GPL}\n * (GPL) Version 2, available from the file COPYING in the main\n"
    " * directory of this source tree, or the BSD license below:\n"
)

# The List names the rows below use (``Held.name``).
NAMES = {
    "0BSD": "BSD Zero Clause License",
    "Apache-2.0": "Apache License 2.0",
    "CC-BY-4.0": "Creative Commons Attribution 4.0 International",
    "MIT-CMU": "CMU License",
    "ISC": "ISC License",
    "MIT": "MIT License",
    "GPL-2.0-only": "GNU General Public License v2.0 only",
    "GPL-3.0-only": "GNU General Public License v3.0 only",
    "Zlib": "zlib License",
    "BSD-3-Clause": 'BSD 3-Clause "New" or "Revised" License',
    "CC0-1.0": "Creative Commons Zero v1.0 Universal",
    "LGPL-2.1-only": "GNU Lesser General Public License v2.1 only",
    "MPL-2.0": "Mozilla Public License 2.0",
}


# IDs of the List, a few: what a word of an offer may be.
LISTED = {
    "0bsd", "agpl-3.0", "apache-2.0", "bsd-2-clause", "bsd-3-clause",
    "cc-by-4.0", "cc0-1.0", "gpl-2.0", "gpl-2.0-only", "gpl-3.0", "isc",
    "lgpl-2.1", "mit", "mit-0", "mit-cmu", "mpl-2.0", "ncsa", "unlicense",
    "wtfpl", "x11", "zlib",
}  # fmt: skip


def held_of(*ids: str, quoted: bool = False) -> Held:
    """The texts *ids* held, each statement *quoted* from one or none, with
    the names and IDs above."""
    return Held(
        lambda: list(ids),
        lambda *_: quoted,
        lambda lic_id: NAMES.get(lic_id, ""),
        lambda word: word.lower() in LISTED,
    )
