# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""The fixed shapes ``choiceoffer.offer_of`` reads the offer of a stated
choice in (roadmap item 91), and the versions ``choicenames`` takes as one.
Each sentence in no shape is one not read."""
# pylint: disable=missing-function-docstring

import time

import pytest
from choice_helpers import held_of
from timing import slack

from licenseid import choiceanswer
from licenseid.choiceanswer import Held, choice_of
from licenseid.choicenames import same_versions
from licenseid.choicenotice import choice_statements
from licenseid.choiceoffer import NOT_READ, UNREAD, names, offer_of

KERNEL = (
    "This software is available to you under a choice of one of two licenses. "
    "You may choose to be licensed under the terms of the GNU General Public "
    "License (GPL) Version 2, available from the file COPYING in the main "
    "directory of this source tree, or the OpenIB.org BSD license below:"
)
XEN = (
    "This program is free software; you can redistribute it and/or modify it "
    "under the terms of the GNU General Public License version 2; or, when "
    "distributed separately from the Linux kernel or incorporated into other "
    "software packages, subject to the following license:"
)


def _offers(text: str) -> list[list[str]]:
    return [offer_of(statement) for statement in choice_statements(text)]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "This software is dual-licensed under the ISC and MIT licenses.",
            ["the ISC | MIT licenses"],
        ),
        ("Dual licensed under WTFPL and MIT:", ["WTFPL | MIT"]),
        (
            KERNEL,
            [
                (
                    "the GNU General Public License (GPL) Version 2"
                    " | the OpenIB.org BSD license below"
                )
            ],
        ),
        (
            (
                "JSZip is dual licensed. At your choice you may use it under the "
                "MIT license *or* the GPLv3 license."
            ),
            ["the MIT license | the GPLv3 license"],
        ),
        ("This file is released under a dual BSD/GPLv2 license.", ["BSD | GPLv2"]),
        (XEN, ["the GNU General Public License version 2 | the following license"]),
        (
            (
                "This software may be distributed under the terms of the MIT "
                "license. Alternatively, this software may be distributed under "
                "the terms of the GNU General Public License version 2."
            ),
            ["the MIT license", "the GNU General Public License version 2"],
        ),
        (
            "This library may be used under either of the following licenses.",
            ["the following licenses"],
        ),
        (
            (
                "This software is dual licensed under the GNU General Public "
                "License as published by the Free Software Foundation; either "
                "version 2 of the License, or (at your option) any later version, "
                "or the MIT license."
            ),
            [
                (
                    "the GNU General Public License version 2 or any later version"
                    " | the MIT license"
                )
            ],
        ),
    ],
)
def test_each_shape_lists_its_names(text: str, expected: list[str]) -> None:
    assert _offers(text)[0] == expected


@pytest.mark.parametrize(
    ("text", "not_read"),
    [
        ("This software is dual licensed under MIT or ISC, unless agreed.", False),
        ("This software is dual licensed. It bundles libfoo under MIT or ISC.", True),
        ("This software is dual licensed under MIT; you must comply with ISC.", False),
        ("This software is dual licensed for non-commercial use: MIT or ISC.", False),
        ("This software is dual licensed. You may use it under MIT or ISC.", False),
    ],
)
def test_words_in_no_shape_give_none(text: str, not_read: bool) -> None:
    (offers,) = _offers(text)
    assert any(offer.startswith(NOT_READ) for offer in offers) is not_read
    choice = choice_of(text, held_of("ISC", "MIT"), "auto")
    expected = "ISC OR MIT" if text.endswith("use it under MIT or ISC.") else ""
    assert choice is not None and choice.expression == expected


def test_an_alternatively_first_stands_for_a_licence_not_read() -> None:
    text = "Alternatively, this software may be distributed under the MIT license."
    assert _offers(text) == [[UNREAD, "the MIT license"]]


@pytest.mark.parametrize(
    ("tail", "expected"),
    [
        ("under MIT or ISC.", ["MIT", "ISC"]),
        (
            "the Apache License, Version 2.0, or MIT",
            ["the Apache License, Version 2.0", "MIT"],
        ),
        ("MIT (or ISC)", ["MIT (or ISC)"]),
        ("MIT or", None),
        ("the MIT license at your option.", ["the MIT license"]),
        (
            "the MIT license (see https://example.org/terms) or ISC",
            ["the MIT license", "ISC"],
        ),
        ("the GPL version 2 or later or MIT", ["the GPL version 2 or later", "MIT"]),
        # A file, or a file or a web address, ends a name; other words stay.
        ("Apache-2.0 (LICENSE-APACHE or COPYING) or MIT", ["Apache-2.0", "MIT"]),
        (
            "Apache-2.0 (LICENSE-APACHE or www.apache.org/licenses) or MIT",
            ["Apache-2.0", "MIT"],
        ),
        (
            "Apache-2.0 (LICENSE-APACHE or a commercial deal) or MIT",
            ["Apache-2.0 (LICENSE-APACHE or a commercial deal)", "MIT"],
        ),
    ],
)
def test_names_splits_a_list(tail: str, expected: list[str] | None) -> None:
    assert names(tail) == expected


@pytest.mark.parametrize(
    ("stated", "own", "expected"),
    [
        ("2", "2.0", True),
        ("2.0", "2", True),
        ("2", "2.1", True),
        ("2.0", "2.1", False),
        ("2.0.1", "2.0", False),
        ("2.1", "2", False),
        ("3", "2.0", False),
        (None, "2.0", True),
        ("2", None, True),
    ],
)
def test_a_version_names_its_licence(
    stated: str | None, own: str | None, expected: bool
) -> None:
    assert same_versions(stated, own) is expected


@pytest.mark.parametrize(
    "run",
    ["a (LICENSE-x or ", "MIT or ", "(", ", ", "version 2 ", "at your option "],
    ids=["file-aside", "or", "bracket", "comma", "version", "option"],
)
def test_a_long_list_costs_linear_time(run: str) -> None:
    text = "This software is dual licensed under " + run * 4000
    start = time.monotonic()
    offer_of(text)
    assert time.monotonic() - start < slack(1.0)


@pytest.mark.parametrize(
    ("text", "held"),
    [
        # An "Alternatively" offers one licence.
        (
            (
                "This software is licensed under the BSD license. Alternatively, "
                "this software may be distributed under the MIT license or the "
                "license below."
            ),
            ("BSD-3-Clause", "MIT"),
        ),
        # Xen's form offers one licence after its "or".
        (
            XEN.replace(
                "the following license", "the MIT license or the license below"
            ),
            ("MIT",),
        ),
    ],
)
def test_a_shape_of_one_licence_lists_one(text: str, held: tuple[str, ...]) -> None:
    choice = choice_of(text, held_of(*held), "auto")
    assert choice is not None and not choice.expression


def test_a_sentence_not_read_gives_none(monkeypatch: pytest.MonkeyPatch) -> None:
    # Only slot words and names in it: none all the same.
    offer = [f"{NOT_READ} the MIT license or the ISC license"]
    monkeypatch.setattr(choiceanswer, "offer_of", lambda _statement: offer)
    text = "This software is dual licensed under the MIT license or the ISC license."
    choice = choiceanswer.choice_of(text, held_of("ISC", "MIT"), "auto")
    assert choice is not None and not choice.expression


DUAL = "This software is dual licensed under "
GNU = "the GNU General Public License"


@pytest.mark.parametrize(
    ("text", "held", "expected"),
    [
        # "any" only of "any later version": a grant of any version is none.
        (f"{DUAL}the MIT license or any version of {GNU}.", ("MIT",), ""),
        (f"{DUAL}the MIT license or {GNU} of any version.", ("MIT",), ""),
        (
            f"{DUAL}the MIT license or {GNU} version 2 or any later version.",
            ("MIT",),
            "MIT OR GPL-2.0-or-later",
        ),
        # A BSD qualifier names the text of its clauses.
        (
            f"{DUAL}the simplified BSD license or MIT.",
            ("BSD-2-Clause", "MIT"),
            "BSD-2-Clause OR MIT",
        ),
        (f"{DUAL}the simplified BSD license or MIT.", ("BSD-3-Clause", "MIT"), ""),
        (f"{DUAL}the revised BSD license or MIT.", ("BSD-2-Clause", "MIT"), ""),
        (f"{DUAL}the new MIT license or the ISC license.", ("ISC", "MIT"), ""),
        # "OpenIB.org" and "BSD" qualify each other only.
        (f"{DUAL}the OpenIB.org MIT license or the ISC license.", ("ISC", "MIT"), ""),
        (f"{DUAL}the BSD MIT license or the ISC license.", ("ISC", "MIT"), ""),
        (
            f"{DUAL}the OpenIB.org BSD license or the MIT license.",
            ("BSD-3-Clause", "MIT"),
            "BSD-3-Clause OR MIT",
        ),
        # One name of the list names one licence.
        (f"{DUAL}the MIT license of the ISC license.", ("ISC", "MIT"), ""),
        (f"{DUAL}the MIT license the ISC license.", ("ISC", "MIT"), ""),
        (f"{DUAL}the MIT license only the ISC license.", ("ISC", "MIT"), ""),
        (
            f"{DUAL}{GNU} (GPL) version 2 or the MIT license.",
            ("MIT",),
            "MIT OR GPL-2.0-only",
        ),
        # Rust's list with Markdown links to its files.
        (
            (
                "Licensed under either of\n * Apache License, Version 2.0, "
                "([LICENSE-APACHE](LICENSE-APACHE) or "
                "http://www.apache.org/licenses/LICENSE-2.0)\n * MIT license "
                "([LICENSE-MIT](LICENSE-MIT) or http://opensource.org/licenses/MIT)"
                "\nat your option."
            ),
            ("Apache-2.0", "MIT"),
            "Apache-2.0 OR MIT",
        ),
    ],
)
def test_each_name_holds_its_slot_only(
    text: str, held: tuple[str, ...], expected: str
) -> None:
    choice = choice_of(text, held_of(*held), "auto")
    assert choice is not None and choice.expression == expected


def test_an_alternatively_of_it_is_none() -> None:
    # "It" may be a part the sentence before names.
    text = (
        f"This program is free software; you can redistribute it under {GNU} "
        "version 2. Alternatively, it may be distributed under the MIT license."
    )
    choice = choice_of(text, held_of("MIT"), "auto")
    assert choice is None or not choice.expression


@pytest.mark.parametrize(
    ("text", "held", "expected"),
    [
        # A name of one plain word: the work or a part, none can tell; it
        # names a text held, so that text alone is half a choice.
        (
            (
                "Dulwich may be used under the conditions of either of two "
                "licenses, the Apache License (version 2.0 or later) or the GNU "
                "General Public License, version 2.0 or later."
            ),
            ("Apache-2.0",),
            "",
        ),
        ("Nothing is dual licensed under the MIT and ISC licenses.", ("MIT",), ""),
        # Its subject is a part: no opinion.
        # At the start of the input a name is the work: a text left out.
        ("Foo is dual licensed under the MIT and ISC licenses.", ("Apache-2.0",), ""),
        ("Examples are dual licensed under the MIT and ISC licenses.", ("MIT",), None),
        ("The Documentation is dual licensed under MIT and ISC.", ("MIT",), None),
        ("Foo was dual licensed under the MIT and ISC licenses.", ("MIT",), None),
        (
            "This product includes Foo. Foo is dual licensed under MIT and ISC.",
            ("MIT",),
            None,
        ),
    ],
)
def test_a_name_no_reader_can_judge_gives_none(
    text: str, held: tuple[str, ...], expected: str | None
) -> None:
    choice = choice_of(text, held_of(*held), "auto")
    assert (choice.expression if choice else None) == expected


def test_any_version_of_a_licence_is_none() -> None:
    text = f"{DUAL}the MIT license or {GNU} version 2, any version."
    choice = choice_of(text, held_of("GPL-2.0-only", "MIT"), "auto")
    assert choice is not None and not choice.expression


def test_a_statement_that_ends_at_a_blank_line_holds_no_more() -> None:
    text = "Dual licensed under WTFPL and MIT:\n\nYou must comply with both."
    assert choice_statements(text) == ["Dual licensed under WTFPL and MIT:\n\n"]


def test_a_statement_is_quoted_by_its_own_sentences() -> None:
    # The MPL's Exhibit A, then a sentence of terms that is not the text's.
    core = "Alternatively, this software may be distributed under the MIT license."
    text = f"This software is free.\n{core} You must comply with its terms."
    held = Held(
        lambda: ["MIT"],
        lambda statement, _ids: "comply" not in statement,
        lambda _lic_id: "MIT License",
    )
    assert choiceanswer.choice_of(text, held, "auto") is None


@pytest.mark.parametrize(
    ("text", "held"),
    [
        # A name after a grant of a work, or that a verb before takes in.
        (
            (
                "Foo is released under the ISC License. NumPy is dual licensed "
                "under the MIT and ISC licenses."
            ),
            ("ISC", "MIT"),
        ),
        (
            (
                "This software is released under the MIT License.\n\nThe library "
                "is dual licensed under the MIT and ISC licenses."
            ),
            ("ISC", "MIT"),
        ),
        (
            (
                "Parts of Foo are derived from JSZip. JSZip is dual licensed under "
                "the MIT and ISC licenses."
            ),
            ("ISC", "MIT"),
        ),
        (
            "Foo is a fork of NumPy. NumPy is dual licensed under MIT and ISC.",
            ("ISC", "MIT"),
        ),
        (
            "Foo comes from NumPy. NumPy is dual licensed under MIT and ISC.",
            ("ISC", "MIT"),
        ),
        (
            "Foo is built with jQuery. jQuery is dual licensed under MIT and ISC.",
            ("ISC", "MIT"),
        ),
    ],
)
def test_a_name_of_a_part_gives_no_opinion(text: str, held: tuple[str, ...]) -> None:
    assert choice_of(text, held_of(*held), "auto") is None


@pytest.mark.parametrize(
    "after",
    [
        # Terms further on in the paragraph, or a grant of other versions.
        " See COPYING for details. Commercial users must use the MIT license.",
        " Commercial users should use MIT.",
        " Except for src/parser.c, which is GPL-3.0.",
        " Documentation: CC-BY-4.0.",
        " Examples are dual licensed under CC0 or MIT.",
        " You may also use any later version of the GPL.",
        " Version 3 of the GPL is excluded.",
        # Both licences apply, anywhere in the input.
        "\n\nYou must comply with both licenses.",
    ],
)
def test_terms_after_the_statement_give_none(after: str) -> None:
    text = f"{DUAL}the GPL version 2 or later and the MIT license.{after}"
    choice = choice_of(text, held_of("GPL-2.0-only", "MIT"), "auto")
    assert choice is not None and not choice.expression
    choice = choice_of(text[: -len(after)], held_of("GPL-2.0-only", "MIT"), "auto")
    assert choice is not None and choice.expression == "GPL-2.0-or-later OR MIT"
