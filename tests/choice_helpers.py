# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Inputs and List names the tests of a stated choice of licences share
(``test_choice_notice``, ``test_choice_offer``)."""

from licenseid.choiceanswer import Held

GPL = "GNU General Public License"
# A choice of two licences, the whole work its subject.
DUAL = "This software is dual licensed under the MIT license or the ISC license."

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
    "MPL-1.1": "Mozilla Public License 1.1",
    "MPL-2.0": "Mozilla Public License 2.0",
}


def held_of(*ids: str, quoted: bool = False, near: bool = False) -> Held:
    """The texts *ids* held, each statement *quoted* from one or none, each
    text *near* a statement that leaves it unnamed or none, with the names
    and IDs above."""
    return Held(
        lambda: list(ids),
        lambda *_: quoted,
        lambda lic_id: NAMES.get(lic_id, ""),
        lambda *_: near,
    )
