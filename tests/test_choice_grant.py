# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Every word of a stated choice is read (roadmap item 91,
``choiceoffer`` and ``choicenames``): a grant, its versions and its "or
later" of the GNU licences, and an "Alternatively" beside a grant."""
# pylint: disable=missing-function-docstring

import pytest
from choice_helpers import GPL, held_of

from licenseid.choiceanswer import choice_of

DUAL = "This software is dual licensed under "

ALT_APACHE = (
    " Alternatively, this software may be distributed under the terms of the "
    "Apache License 2.0."
)
MIT_GPL = f"{DUAL}the MIT license or the {GPL} version 2"
LATER = f"the {GPL} version 2 or any later version"


@pytest.mark.parametrize(
    ("text", "held", "expected"),
    [
        # A clause after the list is no slot of a name: none, whatever it
        # grants.
        (f"{MIT_GPL}; the bundled libfoo is under {LATER}.", ("MIT",), ""),
        (f"{MIT_GPL}, except the parser, which is under {LATER}.", ("MIT",), ""),
        (f"{MIT_GPL}; however, libfoo is under {LATER}.", ("MIT",), ""),
        (f"{MIT_GPL}, unless you agree otherwise.", ("MIT",), ""),
        (f"{MIT_GPL}; you must comply with both.", ("MIT",), ""),
        (f"{DUAL}the modified MIT license or ISC.", ("ISC", "MIT"), ""),
        (
            f"{DUAL}the new BSD license or MIT.",
            ("BSD-3-Clause", "MIT"),
            ("BSD-3-Clause OR MIT"),
        ),
        # Every word of the clause from its phrase is of the list.
        (
            f"{DUAL}for non-commercial use under the MIT license or ISC.",
            ("ISC", "MIT"),
            "",
        ),
        (f"{DUAL[:-7]}(until 2015) under the MIT license or ISC.", ("ISC", "MIT"), ""),
        (
            f"{DUAL}the MIT license or under the ISC license.",
            ("ISC", "MIT"),
            "ISC OR MIT",
        ),
        (
            (
                "This software is licensed under the MIT license. Alternatively, "
                "files in the contrib directory may be distributed under the "
                "Apache License 2.0."
            ),
            ("Apache-2.0", "MIT"),
            "",
        ),
        # A sentence after a bare phrase goes on with it in the present only.
        (
            (
                "This software is dual licensed. It bundles libfoo under the MIT "
                "license or the ISC license."
            ),
            ("ISC", "MIT"),
            "",
        ),
        (
            (
                "This software is dual licensed. It used to be available under the "
                "MIT license or the ISC license."
            ),
            ("ISC", "MIT"),
            "",
        ),
        (
            (
                "This software is dual licensed. You may use it under the MIT "
                "license or the ISC license."
            ),
            ("ISC", "MIT"),
            "ISC OR MIT",
        ),
        # A sentence before an "Alternatively" that grants something itself.
        (
            "This software is not licensed under the MIT license." + ALT_APACHE,
            ("Apache-2.0", "MIT"),
            "",
        ),
        (
            "The vendored parser is licensed under the MIT License." + ALT_APACHE,
            ("Apache-2.0", "MIT"),
            "",
        ),
        ("Portions are MIT-licensed." + ALT_APACHE, ("Apache-2.0", "MIT"), ""),
        (
            "This software is licensed under the MIT license." + ALT_APACHE,
            ("Apache-2.0", "MIT"),
            "Apache-2.0 OR MIT",
        ),
        # "or later" of a licence that is no GNU one is a word left.
        (
            f"{DUAL}the MIT license or the Apache License 2.0 or later.",
            ("Apache-2.0", "MIT"),
            "",
        ),
        (f"{DUAL}MIT OR Apache-2.0-or-later.", ("Apache-2.0", "MIT"), ""),
        # A version more precise than the text's names another licence.
        (f"{DUAL}MIT or the Apache License v2.0.1.", ("Apache-2.0", "MIT"), ""),
        # An "Alternatively" of other files, or of one use: none.
        (
            (
                "This software is licensed under the BSD license. Alternatively, "
                "other files may be distributed under the terms of the MIT license."
            ),
            ("BSD-3-Clause", "MIT"),
            "",
        ),
        (
            (
                "This software is licensed under the BSD license. Alternatively, "
                "when used in the Linux kernel, this software may be distributed "
                "under the terms of the MIT license."
            ),
            ("BSD-3-Clause", "MIT"),
            "",
        ),
        # Rust's list: an item ends at the file that holds its text.
        (
            (
                "Licensed under either of\n * Apache License, Version 2.0, "
                "(LICENSE-APACHE or http://www.apache.org/licenses/LICENSE-2.0)\n"
                " * MIT license (LICENSE-MIT or http://opensource.org/licenses/MIT)"
                "\nat your option."
            ),
            ("Apache-2.0", "MIT"),
            "Apache-2.0 OR MIT",
        ),
    ],
)
def test_every_word_of_the_grant_is_read(
    text: str, held: tuple[str, ...], expected: str | None
) -> None:
    choice = choice_of(text, held_of(*held), "auto")
    assert (choice.expression if choice else None) == expected
