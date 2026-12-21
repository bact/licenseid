# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Which licences the offer of a stated choice names (roadmap item 91):
the names the offer lists (``choiceoffer.offer_of``), the names and
mentions in it (``choicenames``), and the answer ``choiceanswer`` gives.
The rows are made up after the reviews of the choice reader: a third
licence, a name inside other words, a version, a GNU text held."""
# pylint: disable=missing-function-docstring

import pytest
from choice_helpers import GPL, held_of

from licenseid.choiceanswer import choice_of
from licenseid.choicenames import Named, leftover

DUAL = "This software is dual licensed under "


@pytest.mark.parametrize(
    ("text", "held", "expected"),
    [
        # Words after the list are no slot of a name: none.
        (
            f"{DUAL}MIT and Apache-2.0; parts are BSD-3-Clause.",
            ("BSD-3-Clause", "MIT"),
            "",
        ),
        (
            f"{DUAL}MIT or GPL-2.0, like the BSD code it came from.",
            ("BSD-3-Clause",),
            "",
        ),
        (
            f"{DUAL}the MIT license or the GPL, and it links against zlib.",
            ("MIT", "Zlib"),
            "",
        ),
        (
            (
                f"{DUAL}the MIT license or the Apache License 2.0, and includes "
                "code subject to the following license:"
            ),
            ("ISC", "MIT"),
            "",
        ),
        # A name is whole words: "permit licensees" names no MIT.
        (
            f"{DUAL}the Apache License 2.0 or the GPL; we permit licensees to choose.",
            ("Apache-2.0", "MIT"),
            None,
        ),
        # A stated version is the text's: "GPLv2" is no GPL-3.0.
        (f"{DUAL}the MIT license or GPLv2.", ("GPL-3.0-only", "MIT"), None),
        (
            f"{DUAL}the MIT license or GPLv3.",
            ("GPL-3.0-only", "MIT"),
            "GPL-3.0-only OR MIT",
        ),
        (f"{DUAL}the Apache License 1.1 or MIT.", ("Apache-2.0", "MIT"), None),
        # A licence the input does not hold: half a choice, no answer.
        (f"{DUAL}the MIT license or the Apache License 2.0.", ("MIT",), ""),
        (f"{DUAL}MIT or the GPL.", ("MIT",), ""),
        (
            f"{DUAL}the Mozilla Public License, version 1.1, or MIT.",
            ("MIT", "MPL-2.0"),
            None,
        ),
        (
            f"{DUAL}the Apache License 2.0 or terms we permit.",
            ("Apache-2.0", "MIT"),
            None,
        ),
        # A condition after the list, or words in brackets: none.
        (f"{DUAL}ISC or MIT except the Apache-2.0 parts.", ("ISC", "MIT"), ""),
        (f"{DUAL}ISC or MIT (see the Dual License below).", ("ISC", "MIT"), ""),
        # One licence by two names ("Apache License", "Apache-2.0") is one.
        (f"{DUAL}MIT or the Apache License 2.0 (Apache-2.0).", ("MIT",), ""),
        (
            (
                f"{DUAL}the University of Illinois/NCSA Open Source License (NCSA) "
                "and the 3-Clause BSD License."
            ),
            ("BSD-3-Clause",),
            "",
        ),
        # A GNU licence no text held or grant accounts for.
        (
            f"This library is dual licensed under the LGPL and the {GPL} version 2.",
            ("LGPL-2.1-only",),
            "",
        ),
        # A third licence by an ID, a family, or a word before "license".
        (f"{DUAL}MIT, Apache-2.0 or ISC.", ("Apache-2.0", "MIT"), ""),
        (f"{DUAL}MIT/Apache-2.0/Unlicense.", ("Apache-2.0", "MIT"), ""),
        (
            f"{DUAL}the MIT license, the Apache License 2.0, or the zlib license.",
            ("Apache-2.0", "MIT"),
            "",
        ),
        (f"{DUAL}MIT, Apache-2.0 or BSD.", ("Apache-2.0", "MIT"), ""),
        (f"{DUAL}MIT, Apache-2.0 or public domain.", ("Apache-2.0", "MIT"), ""),
        # A third GNU licence beside a GNU text held.
        (f"{DUAL}the MIT license, the GPL or the LGPL.", ("GPL-2.0-only", "MIT"), ""),
        (f"{DUAL}the MIT license, GPL-2.0 or AGPL-3.0.", ("GPL-2.0-only", "MIT"), ""),
        (f"{DUAL}MIT or GPLv3.", ("GPL-2.0-only", "MIT"), None),
        (f"{DUAL}MIT or GPLv2.", ("GPL-2.0-only", "MIT"), "GPL-2.0-only OR MIT"),
        # A name with more after it is another licence.
        (
            f"{DUAL}the Creative Commons Attribution-ShareAlike 4.0 license or MIT.",
            ("CC-BY-4.0", "MIT"),
            None,
        ),
        (f"{DUAL}MIT-0 or ISC.", ("ISC", "MIT"), None),
        (f"{DUAL}BSD or ISC.", ("0BSD", "ISC"), None),
        (f"{DUAL}MIT or ISC.", ("ISC", "MIT-CMU"), None),
        # A version before the name.
        (f"{DUAL}the 2-clause BSD license or MIT.", ("BSD-3-Clause", "MIT"), None),
        (
            f"{DUAL}the 3-clause BSD license or MIT.",
            ("BSD-3-Clause", "MIT"),
            "BSD-3-Clause OR MIT",
        ),
        (f"{DUAL}MIT or version 3 of the GPL.", ("GPL-2.0-only", "MIT"), None),
        (f"{DUAL}MIT, Apache-2.0 or the boost license.", ("Apache-2.0", "MIT"), ""),
        (
            f"{DUAL}MIT, the {GPL} version 2 or the GNU Affero {GPL[4:]}.",
            ("GPL-2.0-only", "MIT"),
            "",
        ),
        (f"{DUAL}MIT, the {GPL} version 2 or GPLv3.", ("GPL-2.0-only", "MIT"), ""),
        (f"{DUAL}MIT, the {GPL} version 2 or GPL-3.0.", ("GPL-2.0-only", "MIT"), ""),
        (
            f"{DUAL}MIT, the {GPL} version 2 or GPL-2.0.",
            ("GPL-2.0-only", "MIT"),
            "GPL-2.0-only OR MIT",
        ),
        (
            f"{DUAL}MIT or Apache-2.0 (see https://example.org/ISC/terms).",
            ("Apache-2.0", "MIT"),
            "Apache-2.0 OR MIT",
        ),
        # A web address names no licence; a word no list holds is one not
        # read: no answer.
        (
            (
                f"{DUAL}the Apache License, Version 2.0 "
                "(http://www.apache.org/licenses/LICENSE-2.0) or the MIT license."
            ),
            ("Apache-2.0", "MIT"),
            "Apache-2.0 OR MIT",
        ),
        (
            f"{DUAL}ISC or MIT (see the Contributor License Agreement).",
            ("ISC", "MIT"),
            "",
        ),
        # A third licence offered, or a word the list does not hold: none.
        (f"{DUAL}MIT, ISC or Apache-2.0.", ("ISC", "MIT"), ""),
        (f"{DUAL}MIT, ISC or the GPL.", ("ISC", "MIT"), ""),
        (
            (
                f"{DUAL}the {GPL} version 2, the MIT license or the GNU Free "
                "Documentation License."
            ),
            ("GPL-2.0-only", "MIT"),
            "",
        ),
        (
            f"{DUAL}the MIT license or the {GPL} version 2 or 3.",
            ("GPL-2.0-only", "MIT"),
            "",
        ),
        (
            (
                f"{DUAL}the MIT license or the Apache License 2.0; or, at your option, "
                "the ISC license."
            ),
            ("Apache-2.0", "MIT"),
            "",
        ),
        (f"{DUAL}MIT OR Apache-2.0 OR BSD License.", ("Apache-2.0", "MIT"), ""),
        (f"{DUAL}the MIT, Apache 2.0 or MPL 2.0 licenses.", ("Apache-2.0", "MIT"), ""),
        (f"{DUAL}MIT, Apache 2.0 or EPL.", ("Apache-2.0", "MIT"), ""),
        # A word that qualifies a name read is of that name.
        (
            f"{DUAL}the {GPL} version 2 or the OpenIB.org BSD license.",
            ("Linux-OpenIB",),
            "Linux-OpenIB OR GPL-2.0-only",
        ),
        (
            f"{DUAL}the MIT or the new BSD license.",
            ("BSD-3-Clause", "MIT"),
            "BSD-3-Clause OR MIT",
        ),
        (f"{DUAL}the MIT or the new license.", ("BSD-3-Clause", "MIT"), None),
        (f"{DUAL}MIT/Apache-2.0.", ("Apache-2.0", "MIT"), "Apache-2.0 OR MIT"),
        (f"{DUAL}ISC or MIT/BSD.", ("ISC", "MIT"), ""),
        # A form glued to a version is read; any other glued word is left.
        (
            f"{DUAL}MIT or GPL-2.0-or-later.",
            ("MIT", "GPL-2.0-only"),
            "MIT OR GPL-2.0-or-later",
        ),
        (
            f"{DUAL}MIT or GPLv2-or-later.",
            ("MIT", "GPL-2.0-only"),
            "MIT OR GPL-2.0-or-later",
        ),
        (f"{DUAL}MIT or GPL-2.0-only.", ("MIT", "GPL-2.0-only"), "MIT OR GPL-2.0-only"),
        (f"{DUAL}MIT or GPL-2.0+.", ("MIT", "GPL-2.0-only"), "MIT OR GPL-2.0-or-later"),
        (f"{DUAL}Apache-2.0-with-LLVM-exception or MIT.", ("Apache-2.0", "MIT"), ""),
        (f"{DUAL}CC0-1.0-like terms or MIT.", ("CC0-1.0", "MIT"), ""),
        (
            f"{DUAL}MIT's terms or Apache-2.0.",
            ("Apache-2.0", "MIT"),
            "",
        ),
        # A version is that of the name nearest it, in its part first.
        (
            f"{DUAL}the 3-clause BSD license or GPL version 2 or 3.",
            ("BSD-3-Clause", "GPL-2.0-only"),
            "",
        ),
        (
            f"{DUAL}the BSD-3-Clause license or the GPL v2 or v3.",
            ("BSD-3-Clause", "GPL-2.0-only"),
            "",
        ),
        (
            f"{DUAL}the Apache License 2.0 or the LGPL version 2.1 or 2.0.",
            ("Apache-2.0", "LGPL-2.1-only"),
            "",
        ),
        (
            f"{DUAL}the 3-clause BSD license or GPL version 2.",
            ("BSD-3-Clause", "GPL-2.0-only"),
            "BSD-3-Clause OR GPL-2.0-only",
        ),
        (
            (
                f"{DUAL}the MIT license or the {GPL} as published by the Free "
                "Software Foundation, version 2."
            ),
            ("MIT",),
            "MIT OR GPL-2.0-only",
        ),
        # Three texts held, each named: no opinion.
        (f"{DUAL}ISC, MIT or Apache-2.0.", ("Apache-2.0", "ISC", "MIT"), None),
        # "the following licenses" points at the two texts after it.
        (
            "This software is available under either of the following licenses:",
            ("Apache-2.0", "MIT"),
            "Apache-2.0 OR MIT",
        ),
        (
            "This software is available under either of the following license:",
            ("Apache-2.0", "MIT"),
            None,
        ),
    ],
)
def test_the_offer_decides_the_parties(
    text: str, held: tuple[str, ...], expected: str | None
) -> None:
    choice = choice_of(text, held_of(*held), "auto")
    assert (choice.expression if choice else None) == expected


def test_an_exception_before_alternatively_is_no_party() -> None:
    text = (
        "This software may be distributed under the terms of the MIT license, "
        "except the BSD-licensed parser.\nAlternatively, this software may be "
        f"distributed under the terms of the {GPL} version 2."
    )
    assert choice_of(text, held_of("BSD-3-Clause"), "auto") is None
    # The sentence before grants more than one licence: none.
    choice = choice_of(text, held_of("MIT"), "auto")
    assert choice is not None and not choice.expression
    other = text.replace(", except the BSD-licensed parser", "; see Apache-2.0")
    choice = choice_of(other, held_of("MIT"), "auto")
    assert choice is not None and not choice.expression
    # One grant before it: the choice of both.
    one = text.replace(", except the BSD-licensed parser", "")
    choice = choice_of(one, held_of("MIT"), "auto")
    assert choice is not None and choice.expression == "MIT OR GPL-2.0-only"


# The GPL's own "How to Apply" grants later versions: never the offer's.
APPENDIX = (
    "\n\nThis program is free software; you can redistribute it and/or modify "
    f"it under the terms of the {GPL} as published by the Free Software "
    "Foundation; either version 2 of the License, or (at your option) any "
    "later version."
)


@pytest.mark.parametrize(
    ("words", "expected", "guessed"),
    [
        ("version 2 only", "GPL-2.0-only OR MIT", ""),
        ("version 2", "GPL-2.0-only OR MIT", "GPL-2.0-only"),
        (
            "version 2 or (at your option) any later version",
            "GPL-2.0-or-later OR MIT",
            "",
        ),
    ],
)
def test_the_form_of_a_held_gnu_text_is_the_offers(
    words: str, expected: str, guessed: str
) -> None:
    text = f"{DUAL}the MIT license or the {GPL} {words}.{APPENDIX}"
    # An "only" outside the offer states nothing of it.
    elsewhere = " The GPL version 2 only applies to the kernel." if guessed else ""
    choice = choice_of(text + elsewhere, held_of("GPL-2.0-only", "MIT"), "auto")
    assert choice is not None
    assert (choice.expression, choice.guessed) == (expected, guessed)


def test_an_alternative_to_a_licence_never_named() -> None:
    # The Mozilla tri-licence: the MPL sentence before is no grant read.
    mpl = (
        "The contents of this file are subject to the Mozilla Public License "
        "Version 1.1. Alternatively, the contents of this file may be used "
        "under the terms of the LGPL 2.1 or later, or the Apache License 2.0."
    )
    choice = choice_of(mpl, held_of("Apache-2.0"), "auto")
    assert choice is not None and not choice.expression
    # A licence text whose conditions come before (Linux's tipc headers),
    # none held.
    bsd = (
        "3. Neither the names of the copyright holders nor the names of its "
        "contributors may be used to endorse or promote products.\n"
        "Alternatively, this software may be distributed under the terms of "
        f"the {GPL} version 2."
    )
    choice = choice_of(bsd, held_of(), "auto")
    assert choice is not None and not choice.expression
    # The text held before it is the one it is an alternative to.
    choice = choice_of(bsd, held_of("BSD-3-Clause"), "auto")
    assert choice is not None and choice.expression == "BSD-3-Clause OR GPL-2.0-only"
    # Both texts held are named: the one never named is a third.
    named = bsd.replace(f"the {GPL} version 2", "the ISC or the MIT license")
    choice = choice_of(named, held_of("ISC", "MIT"), "auto")
    assert choice is not None and not choice.expression
    # Two texts no statement names: one is of a part.
    assert choice_of(bsd, held_of("BSD-3-Clause", "ISC"), "auto") is None


GRANT = (
    "This program is free software; you can redistribute it and/or modify it "
    f"under the terms of the {GPL} as published by the Free Software "
    "Foundation; either version 2 of the License, or (at your option) any "
    "later version.\n\nAlternatively, this software may be distributed under "
    "the terms of the BSD license."
)


def test_the_gnu_form_is_read_from_the_whole_statement() -> None:
    held = held_of("BSD-3-Clause", "GPL-2.0-only")
    choice = choice_of(GRANT, held, "auto")
    assert (
        choice is not None and choice.expression == "BSD-3-Clause OR GPL-2.0-or-later"
    )
    assert not choice.guessed
    # The version stated after the name, in its own clause.
    plain = GRANT.replace(
        "; either version 2 of the License, or (at your option) any later version",
        " version 2",
    )
    choice = choice_of(plain, held, "auto")
    assert choice is not None and choice.expression == "BSD-3-Clause OR GPL-2.0-only"
    assert choice.guessed == "GPL-2.0-only"


def test_the_gnu_form_of_the_sentence_before_is_read() -> None:
    # The sentence before an "Alternatively" grants no licence of the work
    # but names the text held: its form is that party's.
    text = (
        f"The contents of this file are subject to the {GPL} version 2 or "
        "later. Alternatively, this software may be distributed under the "
        "MIT license."
    )
    choice = choice_of(text, held_of("GPL-2.0-only", "MIT"), "auto")
    assert choice is not None and choice.expression == "GPL-2.0-or-later OR MIT"


MPL = (
    "The contents of this file are subject to the Mozilla Public License "
    'Version 1.1 (the "License"); you may not use this file except in '
    "compliance with the License.\n\nAlternatively, the contents of this "
    "file may be used under the terms of the GNU General Public License "
    "Version 2 or later."
)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (MPL, "MPL-1.1 OR GPL-2.0-or-later"),
        (MPL.replace("Version 1.1", "Version 1.0"), None),
        (MPL.replace("Mozilla", "Netscape"), None),
        (MPL.replace("Mozilla Public License Version 1.1", "Foo Public License"), None),
    ],
)
def test_the_sentence_before_names_the_text_held(
    text: str, expected: str | None
) -> None:
    choice = choice_of(text, held_of("MPL-1.1"), "auto")
    assert (choice.expression if choice else None) == expected


@pytest.mark.parametrize(
    ("offer", "spans", "left"),
    [
        # A version agrees with the name nearest it: "3" with BBB's.
        ("AAA the 3 BBB", [Named(0, 3, "2"), Named(10, 13, "3")], []),
        ("AAA the 3 BBB", [Named(0, 3, "3"), Named(10, 13, "2")], ["3"]),
        # On a tie, the name before it.
        ("AAA 3 BBB", [Named(0, 3, "3"), Named(6, 9, "2")], []),
        # A name in its part comes before a nearer one in another part.
        ("MIT, 3 of the BSD", [Named(0, 3, ""), Named(14, 17, "3")], []),
        # "later" is of a GNU name nearest it in its clause.
        ("AAA or later", [Named(0, 3, "2", gnu=True)], []),
        ("AAA or later", [Named(0, 3, "2")], ["later"]),
        ("AAA | or later", [Named(0, 3, "2", gnu=True)], ["later"]),
    ],
)
def test_a_version_is_that_of_the_name_nearest_it(
    offer: str, spans: list[Named], left: list[str]
) -> None:
    assert leftover(offer, spans) == left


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
            None,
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
            None,
        ),
        (
            "The vendored parser is licensed under the MIT License." + ALT_APACHE,
            ("Apache-2.0", "MIT"),
            None,
        ),
        ("Portions are MIT-licensed." + ALT_APACHE, ("Apache-2.0", "MIT"), None),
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
        (f"{DUAL}MIT or the Apache License v2.0.1.", ("Apache-2.0", "MIT"), None),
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
