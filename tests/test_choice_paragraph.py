# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""What around a stated choice of licences decides whose choice it is
(roadmap item 91, ``choicenotice``): the sentences after it in its
paragraph, the lines before it, and a grant of the work before it."""
# pylint: disable=missing-function-docstring

from __future__ import annotations

import time

import pytest
from choice_helpers import held_of
from timing import slack

from licenseid.choiceanswer import choice_of, shares_words
from licenseid.choicelines import foreword
from licenseid.choicenotice import choice_statements, doubtful_statements

DUAL = "This software is dual licensed under the MIT license or the ISC license."
RUST = (
    "Licensed under either of\n * Apache License, Version 2.0 (LICENSE-APACHE)\n"
    " * MIT license (LICENSE-MIT)\nat your option."
)


@pytest.mark.parametrize(
    "after",
    [
        " The bundled readline is licensed under the GNU GPL version 3.",
        " You must comply with both.",
        " Each file is subject to both licenses.",
        " Commercial users must use the ISC license.",
        " Commercial users should use ISC.",
        " Except for src/parser.c, which is GPL-2.0.",
        " Documentation: CC-BY-4.0.",
        " Thanks to all contributors.",
        " See COPYING; only the MIT license applies to src/.",
        # A pointer in no fixed shape: its words may be terms.
        " See LICENSE.txt, except for files in lib/ which are proprietary.",
        " See https://example.org/ for the terms of the Windows build.",
        " See COPYING; the GUI is under the GPL.",
        " See COPYING, but the GUI is under the GPL.",
        " See COPYING for details; the Windows build is under the GPL.",
        # A copyright line holds only its own line.
        "\nCopyright (c) 2020 Alice Smith\nThe GUI in gui/ is under the GPL.",
        "\nCopyright (c) 2020 Alice Smith\nSee COPYING.",
        # A statement that is no choice of the work is terms of this one.
        " LibYAML is dual licensed as well. Commercial users must pay.",
        " This software is not dual licensed for the GUI.",
    ],
)
def test_a_next_sentence_of_terms_is_part_of_the_statement(after: str) -> None:
    # It may make the choice one of both, or limit it: the statement holds
    # it, and no reader reads past it.
    text = f"{DUAL}{after}"
    assert choice_statements(text) == [text]
    assert choice_statements(f"{text}\n\nThanks.") == [text]


@pytest.mark.parametrize(
    "after",
    [
        " See COPYING for details.",
        " See LICENSE-MIT and LICENSE-ISC.",
        " See license.txt for details.",
        " See docs/licenses for details.",
        " See the file LICENSE-MIT or LICENSE-ISC for more details.",
        " See https://example.org/license for details.",
        " Copyright 2020 The Authors.",
        "\nCopyright (c) 2020 Alice Smith",
        "\n * Copyright (c) 2020 Alice Smith.\n * See COPYING.",
        "\n\nThe bundled readline is licensed under the GPL.",
        "\n *\n * Each file is subject to both licenses.",
        "\r\n\r\nThe bundled readline is licensed under the GPL.",
        " You may use this software under either of the following licenses.",
    ],
)
def test_a_next_sentence_of_no_terms_is_not(after: str) -> None:
    # A pointer, a copyright line, another paragraph, or a statement of
    # its own.
    assert DUAL in choice_statements(f"{DUAL}{after}")


def test_a_paragraph_past_the_reach_is_joined() -> None:
    # Sentences no reader looks at may hold terms: no answer.
    lines = "Copyright 2020 Alice Smith.\n"
    assert choice_statements(f"{DUAL}\n{lines * 13}") == [DUAL]
    (statement,) = choice_statements(f"{DUAL}\n{lines * 16}")
    assert statement != DUAL
    (statement,) = choice_statements(f"{DUAL} {'See COPYING. ' * 40}")
    assert statement != DUAL


@pytest.mark.parametrize(
    "text",
    [
        f"MyApp is released under the MIT license.\n\n{RUST}",
        (
            "MyApp is released under the MIT license.\n\nThe src/vendor directory "
            "is copied from smallvec. Dual licensed under the MIT license or the "
            "Apache License 2.0."
        ),
        f"This software is licensed under the MIT license.\n\n{DUAL}",
        # Whatever it grants: the reader cannot tell a part from the work.
        f"The bundled getopt.c is licensed under the MIT license.\n\n{DUAL}",
        f"Foo is released under the MIT license.\n\n{RUST}",
        f"This crate is released under the MIT license, below.\n\n{RUST}",
        f"Licensed under the MIT license.\n\n{DUAL}",
        f"Foo is hereby licensed under the MIT license.\n\n{RUST}",
        (
            "This program is free software; you can redistribute it under the "
            f"terms of the GNU General Public License.\n\n{RUST}"
        ),
    ],
)
def test_a_choice_after_a_grant_of_the_work_is_none(text: str) -> None:
    # The work has its licence: the choice is that of a part.
    assert not choice_statements(text)
    held = held_of("Apache-2.0", "MIT", "ISC")
    assert choice_of(text, held, "auto") is None


@pytest.mark.parametrize(
    "text",
    [
        RUST,
        f"## License\n\n{RUST}",
        "Copyright (c) 2020 Alice Smith\n\n" + DUAL,
    ],
)
def test_a_choice_with_no_grant_before_is_read(text: str) -> None:
    assert len(choice_statements(text)) == 1


def test_a_choice_beside_a_grant_of_the_work_is_read() -> None:
    # "may also be" offers its licence beside the grant before it.
    text = (
        "This file is licensed under the GPL version 2. This header file may "
        "also be distributed under the terms of the MIT license."
    )
    assert len(choice_statements(text)) == 1


@pytest.mark.parametrize(
    "text",
    [
        "JSZip is dual\nlicensed under MIT or GPLv3.",
        " * JSZip is dual\n * licensed under MIT or GPLv3.",
        "JSZip is dual  licensed under MIT or GPLv3.",
    ],
)
def test_a_wrapped_phrase_is_read(text: str) -> None:
    assert len(choice_statements(text)) == 1


def test_crlf_ends_a_paragraph() -> None:
    text = "JSZip is dual licensed under MIT or GPLv3.\r\n\r\nThe MIT License\r\n"
    assert choice_statements(text) == ["JSZip is dual licensed under MIT or GPLv3."]


@pytest.mark.parametrize("size", [200, 390])
def test_a_long_word_before_a_statement_costs_linear_time(size: int) -> None:
    text = "a" * size + "!\nJSZip is dual licensed under MIT or GPLv3."
    started = time.monotonic()
    assert not choice_statements(text)
    assert time.monotonic() - started < slack(0.5)


def test_many_sentences_before_a_late_grant_cost_linear_time() -> None:
    text = (
        "Foo bar baz. " * 2000
        + "This program is released under the MIT license. "
        + "This software is dual licensed. " * 2000
    )
    started = time.monotonic()
    assert not choice_statements(text)
    assert time.monotonic() - started < slack(1.0)


@pytest.mark.parametrize("lead", ["", ":"])
def test_a_long_line_of_years_before_a_statement_costs_linear_time(
    lead: str,
) -> None:
    line = "Copyright" + " 2000" * 4000 + f" <{lead}"
    text = f"Foo uses these.\n{line}\n\n{DUAL}" if lead else f"{DUAL}\n{line}"
    started = time.monotonic()
    choice_statements(text)
    assert time.monotonic() - started < slack(0.5)


def test_a_dropped_choice_after_a_statement_is_its_terms() -> None:
    # The third sentence is no choice of the work (a grant is before it):
    # it and the condition after it are terms of the "Alternatively".
    text = (
        "This software may be distributed under the terms of the MIT License. "
        "Alternatively, this software may be distributed under the terms of "
        "the ISC License. This software is dual licensed. Commercial users "
        "must use the ISC License."
    )
    choice = choice_of(text, held_of("MIT", "ISC"), "auto")
    assert choice is not None and not choice.expression


def test_may_also_be_takes_in_the_grant_before() -> None:
    text = (
        "This software is released under the MIT License. This software may "
        "also be distributed under the terms of the ISC License."
    )
    choice = choice_of(text, held_of("MIT", "ISC"), "auto")
    assert choice is not None and choice.expression == "MIT OR ISC"
    choice = choice_of(text, held_of("MIT"), "auto")
    assert choice is not None and not choice.expression


@pytest.mark.parametrize(
    ("heading", "read"),
    [
        ("FooJS", True),
        ("## License", True),
        ("Copyright and licensing", True),
        ("Copyright (c) 2020 Foo", True),
        ("(c) 2020 Foo", True),
        ("(c) Vendored code", False),
        ("Licensing and copyright", True),
        ("Foo", False),
        ("NOTICE", False),
        ("Bundled libraries", False),
        ("## Dependencies", False),
        ("This product bundles FooJS", False),
        ("Copyright (c) 2020 Foo Inc. This product bundles FooJS.", False),
        ("Copyright 2015-present Foo", True),
        ("Copyright 2020 Jos\u00e9 Garc\u00eda", True),
        ("Copyright 2020 Foo bundles BarJS", False),
    ],
)
def test_only_a_heading_of_the_licence_or_the_name_opens(
    heading: str, read: bool
) -> None:
    text = f"{heading}\n\nFooJS is dual licensed under the MIT License or ISC."
    assert bool(choice_statements(text)) is read


def test_a_third_party_word_anywhere_before_makes_a_part() -> None:
    text = "Third Party Licenses\n\n" + "Lorem ipsum.\n" * 40 + f"\n{RUST}"
    assert not choice_statements(text)
    assert choice_statements(RUST)


def test_a_text_the_work_leaves_out_gives_none() -> None:
    choice = choice_of(DUAL, held_of("MIT", "ISC", "Zlib"), "auto")
    assert choice is not None and not choice.expression


@pytest.mark.parametrize(
    "after",
    [
        "\nCopyright 2020 Foo; the parser is GPL-2.0 only",
        "\nCopyright 2020 Foo; see the parser",
        "\rCopyright 2020 Foo\rThe parser in src/ is licensed under the GPL.",
        "\n(c) the parser is GPL.",
        " See EXCEPTIONS for details.",
        " See below.",
    ],
)
def test_a_line_like_a_pointer_or_copyright_is_terms(after: str) -> None:
    assert choice_statements(f"{DUAL}{after}") != [DUAL]


@pytest.mark.parametrize(
    "text",
    [
        "Not dual licensed under MIT or ISC.",
        "Dulwich is never dual licensed under MIT or ISC.",
    ],
)
def test_a_negated_phrase_states_nothing(text: str) -> None:
    assert not choice_statements(text)
    assert not doubtful_statements(text)


@pytest.mark.parametrize(
    "text",
    [
        # A "may also be" beside a grant of a part, as an "Alternatively".
        (
            "The bundled zlib is licensed under the zlib License. This file may "
            "also be distributed under the terms of the MIT License."
        ),
        (
            "Parts of this code are licensed under the ISC License. This software "
            "may also be distributed under the terms of the MIT License."
        ),
        # The grant before is of a name or "the" work after another sentence.
        (
            "MyApp bundles a library. The library is released under the ISC "
            "license. Alternatively, this software may be distributed under the "
            "terms of the MIT license."
        ),
        (
            "MyApp is a tool. It bundles NumPy. NumPy is released under the ISC "
            "license. Alternatively, this software may be distributed under the "
            "terms of the MIT license."
        ),
        # Terms before the statement in its paragraph, or a line leading in.
        f"The following applies only to the files in src/. {DUAL}",
        f"Commercial users must buy a license. {DUAL}",
        f"lib/foo.c:\n\n{DUAL}",
        f"In the directory src/vendor/libfoo:\n\n{DUAL}",
        # A copyright line with words of terms.
        f"{DUAL} Copyright (C) 2020 Foo, excluding the logo, which is proprietary",
        f"{DUAL} Copyright 2020 Foo, but the GPL applies to src/parser",
        f"{DUAL} (c) 2020 Foo, all rights reserved, no commercial use",
        f"{DUAL} \u00a9 2020 Foo GmbH, for non-commercial use",
        f"{DUAL}\nCopyright 2020 the parser in src is not ours at all really",
        # Terms before the grant an "Alternatively" goes with.
        (
            "Commercial users must buy a license. This software may be "
            "distributed under the terms of the MIT license. Alternatively, this "
            "software may be distributed under the terms of the ISC license."
        ),
        # A paragraph before it longer than is read.
        "Copyright 2020 Abc.\n" * 25 + DUAL,
        f"{DUAL}\nCopyright 2020 Foo\nNot for military use",
        f"{DUAL}\nCopyright 2020 GPL applies to the GUI",
        f"{DUAL}\nCopyright 2020 Foo GPLv2 code by Bar",
        f"{DUAL}\nCopyright 2020 Foo icons are CC-BY-4.0",
        f"{DUAL}\nCopyright 2020 Foo Commercial users must pay",
        f"{DUAL}\nCopyright 2020 Foo GUI is Zlib",
        f"{DUAL}\nCopyright 2020 Foo GPL",
        f"{DUAL}\nCopyright 2020 Foo, Fonts Under OFL",
        f"{DUAL}\nCopyright 2020 Foo, Tests BSD Only",
        f"{DUAL}\nCopyright 2020 Foo, Tests BSD",
        f"{DUAL}\nCopyright 2020 Foo, Docs CC-BY-4.0",
        f"{DUAL}\nCopyright 2020 Foo, Docs CC-BY-SA",
        f"{DUAL}\nCopyright 2020 Foo, Fonts OFL",
        f"{DUAL}\nCopyright 2020 Foo, Zlib",
        f"{DUAL}\nCopyright 2020 Foo, Commercial",
        f"{DUAL}\nCopyright 2020 Foo Bar Baz Qux Quux Corge Grault",
        # A line alone before it, past the opening: the part it is of.
        f"Foo uses the following libraries:\n\nlibbar\n\n{DUAL}",
        f"Foo uses the following libraries:\n\nlibbar 1.2.3\n\n{DUAL}",
        f"Foo includes these.\n\nlibfoo 1.2\nCopyright (c) 2010 Foo Authors\n\n{DUAL}",
        f"Foo uses these.\n\nBundled license\n\n{DUAL}",
        f"Foo uses these.\n\nMyLib License\n\n{DUAL}",
        f"Foo is a fork of Bar.\n\n## Original license\n\n{DUAL}",
        f"Foo uses libbar.\n\nlibbar license:\n\n{DUAL}",
        f"Foo bundles this.\n\nhttps://github.com/foo/libbar\n\n{DUAL}",
        f"Foo uses these.\nhttps://example.org/foo\n\n{DUAL}",
        f"Foo uses these.\n\nhttps://libfoo.org\n\n{DUAL}",
        f"Foo uses these.\n\nChart.js\n\n{DUAL}",
        f"Foo uses these.\n\nsocket.io\n\n{DUAL}",
        f"Foo uses these.\n\njszip@3.10.1\n\n{DUAL}",
        (
            "Foo uses these.\n\nThe files in vendor/ are covered by the following "
            f"notice.\n\n{DUAL}"
        ),
        f"Foo uses these.\n\nFoo includes libfoo. Its notice follows.\n\n{DUAL}",
        f"Foo uses these.\n\nThe notice below covers src/foo.\n\n{DUAL}",
        f"Foo uses these.\n\nThis text applies only to src/foo.\n\n{DUAL}",
        f"The notice below covers src/foo.\n\n{DUAL}",
        f"Foo\n\nIn src/vendor/libfoo:\n\nCopyright (c) 2005 Foo Inc.\n\n{DUAL}",
        f"Foo\n\nlibfoo 1.2.3\n\nCopyright (c) 2005 Foo Inc.\n\n{DUAL}",
        f"Foo\n\nIts notice follows.\n\nCopyright (c) 2005 Foo Inc.\n\n{DUAL}",
        f"Foo\n\nThe following notice covers vendor/, e.g. libfoo.\n\n{DUAL}",
        f"Foo\n\nThe notice below is from Acme Inc. and covers vendor/.\n\n{DUAL}",
        (
            "Foo\n\nThe files in vendor/ are covered by the following notice. "
            f"Thanks.\n\n{DUAL}"
        ),
        f"Foo\n\nThe files in vendor/ are covered by the following\nnotice.\n\n{DUAL}",
        f" * Foo\n *\n * Its notice\n * follows.\n *\n * {DUAL}",
        f"Foo\n\n{DUAL}\n本软件仅限非商业用途使用。",
        f"Foo\n\n{DUAL} (только для некоммерческого использования)",
        f"Foo\n\n{DUAL[:-1]} (только для некоммерческого использования).",
        f"Foo\n\n{DUAL}\n商用利用は禁止します。",
        f"Foo uses these.\nChart.js\n\n{DUAL}",
        f"Foo uses these.\njszip@3.10.1\n\n{DUAL}",
        f"Foo uses these.{' ' * 450}\nlibbar\n\n{DUAL}",  # no first line
        f"Foo uses these.\n\nCopyrighted files from vendor/libfoo\n\n{DUAL}",
        f"Foo uses these.\n\n# jQuery UI\n\n{DUAL}",
        f"Foo uses these.\n\njQuery UI\n---------\n\n{DUAL}",
        f"Foo uses these.\n\nlibbar (https://example.org/libbar)\n\n{DUAL}",
        f"Foo uses these.\n\n## libbar\n\n{DUAL}",
        f"{DUAL}\nCopyright 2020 Foo, all rights re\u017ferved",
        # A copyright line that leads in.
        f"Copyright (c) 2020 Foo Inc. The notice below covers src/ only:\n\n{DUAL}",
        # A third licence, or a licence named by no List word.
        "This software is dual licensed under the X11 license or the ISC license.",
        (
            "Parts of it are under the MIT License. Alternatively, this software "
            "may be distributed under the terms of the ISC license."
        ),
    ],
)
def test_a_doubt_around_a_statement_gives_none(text: str) -> None:
    # Never one licence alone: the tiers' answer would be half a choice.
    held = ("MIT", "Zlib") if "zlib" in text else ("ISC", "MIT")
    choice = choice_of(text, held_of(*held), "auto")
    assert choice is not None and not choice.expression


@pytest.mark.parametrize(
    "text",
    [
        DUAL,
        f"Copyright (c) 2005 Mellanox Technologies. All rights reserved.\n\n{DUAL}",
        f"Copyright (c) 2005 Mellanox Technologies. All rights reserved.\n{DUAL}",
        f"License:\n\n{DUAL}",
        f" * License:\n *\n * {DUAL}",
        f"{DUAL}\nCopyright (c) 2020 Alice Smith <alice@example.org>",
        f"{DUAL}\nCopyright 2019-2021 Foo, Inc. All rights reserved.",
        f"{DUAL}\nCopyright 2019, 2020 Foo.",
        f"{DUAL}\nCopyright 2020 Foo, all rights reserved",
        f"Copyright 2015-present Foo\n\n{DUAL}",
        f"{DUAL}\nCopyright 2020 Jos\u00e9 Garc\u00eda",
        f"{DUAL}\nCopyright 2020 The Apache Software Foundation",
        f"{DUAL}\nCopyright (c) 2020 the Foo authors and contributors",
        f"{DUAL}\nCopyright 2020 foo.example.org",
        f"Foo uses these.\n\n## License\n\n{DUAL}",
        f"Foo uses these.\n\nWe thank all contributors.\n\n{DUAL}",
        f"FooJS\n\n{DUAL}",
        f"Foo uses these.\nwww.example.com\n\n{DUAL}",
        f"Foo uses these.\nfoo@example.com\n\n{DUAL}",
        f"Foo uses these.\nhttps://example.org/\n\n{DUAL}",
        f"Foo uses these.\n<https://example.org>\n\n{DUAL}",
        f"Foo uses these.\nMaintainer: Jane Doe <jane@example.com>\n\n{DUAL}",
        f"Foo uses these.\nWritten by Jane Doe\n\n{DUAL}",
        f"Foo uses these.\nContact Jane Doe\n\n{DUAL}",
        f"Foo uses these.\n\n## Legal\n\n{DUAL}",
        f"Foo uses these.\n\n## License and warranty\n\n{DUAL}",
        f"/*\n * foo.c - Driver for the Foo controller\n *\n * {DUAL}\n */",
        f"/* Foo NIC Driver\n * Copyright (c) 2015 Foo Corporation\n *\n * {DUAL}\n */",
        # A heading, a copyright or author line before it leads into nothing.
        f"Foo uses these.\n\nLicense\n=======\n\n{DUAL}",
        f"Foo uses these.\nAuthor: Jane Doe <jane@example.com>\n\n{DUAL}",
        f"Foo uses these.\n(C) Copyright IBM Corp. 2005\n\n{DUAL}",
        f"{DUAL}\nCopyright 2020 Mozilla Foundation",
        f"{DUAL}\nCopyright 2020 Mozilla Corporation",
        f"{DUAL}\nCopyright 2020 Apple Inc.",
        f"Foo uses these.\nCopyright (C) 2019-2020 by Foo Bar\n\n{DUAL}",
        f"/*\n * {DUAL}\n * Copyright (c) 2020 Alice Smith\n */\n\nMIT text",
        f"# {DUAL}\n# Copyright (c) 2020 Alice Smith\n#\n\nMIT text",
        (
            "This software may be distributed under the terms of the MIT license. "
            "Alternatively, this software may be distributed under the terms of "
            "the ISC license."
        ),
    ],
)
def test_a_statement_with_harmless_lines_is_read(text: str) -> None:
    choice = choice_of(text, held_of("ISC", "MIT"), "auto")
    assert choice is not None and choice.expression == "ISC OR MIT"


def test_no_text_held_and_no_gnu_grant_is_no_opinion() -> None:
    assert choice_of(DUAL, held_of(), "auto") is None


def test_an_alternative_after_the_conditions_of_a_text_held() -> None:
    # The sentences before it are those of the BSD text held, no terms.
    text = (
        "Redistribution and use in source and binary forms are permitted "
        "provided that the following conditions are met:\n1. Redistributions "
        "of source code must retain the above copyright notice.\n2. Neither "
        "the name of the author nor the names of contributors may be used to "
        "endorse products.\nAlternatively, this software may be distributed "
        "under the terms of the GNU General Public License version 2."
    )
    choice = choice_of(text, held_of("BSD-3-Clause", near=True), "auto")
    assert choice is not None and choice.expression == "BSD-3-Clause OR GPL-2.0-only"


def test_a_window_shares_whole_words_only() -> None:
    window = "a b c d e f g h i j k l"
    words = window.split()
    grams = zip(words, words[1:], words[2:])
    assert shares_words(window, window)
    # Each of its 3-grams in the text, but glued to other words.
    assert not shares_words(window, " ".join(f"z{a} {b} {c}z" for a, b, c in grams))
    assert not shares_words("a b c d e f g h i", window)  # too few 3-grams


@pytest.mark.parametrize(
    "text",
    [
        f"Foo uses these.\n\nThird-party licenses:\n\n{DUAL}",
        f"Third Party Licenses\n\nFoo bundles these.\n\n{DUAL}",
        f"Third-party notices\n\n{DUAL}",
        f"This repository holds third-party code.\n\n{DUAL}",
    ],
)
def test_this_software_after_a_third_party_word_states_none(text: str) -> None:
    # A notice copied for a component: "This software" is that component.
    assert not choice_statements(text)


@pytest.mark.parametrize(
    "version",
    ["v2+", "version 2+", "v2.0+", "(>= 2)", ">=2", "2.0+", "2+", "(\u2265 2)", "v2 +"],
)
def test_a_mark_of_later_versions_in_words_gives_none(version: str) -> None:
    text = (
        "This software is dual licensed under the MIT license or the GNU General "
        f"Public License {version}."
    )
    held = held_of("MIT", "GPL-2.0-only")
    choice = choice_of(text, held, "auto")
    assert choice is not None and not choice.expression
    plain = choice_of(text.replace(version, "v2"), held, "auto")
    assert plain is not None and plain.expression == "MIT OR GPL-2.0-only"


@pytest.mark.parametrize("line", ["https://acme.com", "jane@acme.com"])
def test_a_copyright_paragraph_with_an_address_is_passed_over(line: str) -> None:
    text = f"Acme Widgets\n\nCopyright (c) 2020 Acme Inc.\n{line}\n\n{DUAL}"
    choice = choice_of(text, held_of("ISC", "MIT"), "auto")
    assert choice is not None and choice.expression == "ISC OR MIT"


def test_a_pointer_in_an_earlier_paragraph_leads_nothing_in() -> None:
    text = f"Foo\n\nIts notice follows\nhere\n\nFoo is great.\n\n{DUAL}"
    choice = choice_of(text, held_of("ISC", "MIT"), "auto")
    assert choice is not None and choice.expression == "ISC OR MIT"


def test_a_long_word_before_an_alternative_costs_linear_time() -> None:
    text = f"Foo driver\n{'x' * 40000} @\n\nAlternatively, use the ISC license."
    started = time.monotonic()
    foreword(text, text.index("Alternatively"))
    assert time.monotonic() - started < slack(0.5)


def test_an_alternative_to_no_text_held_gives_none() -> None:
    # random.c: "ALTERNATIVELY, ... the GNU General Public License" inside a
    # BSD text the input does not hold whole; its tiers' answer is half.
    text = (
        "Redistribution and use in source and binary forms are permitted.\n\n"
        "ALTERNATIVELY, this product may be distributed under the terms of the "
        "GNU General Public License, in which case the provisions of the GPL are "
        "required INSTEAD OF the above restrictions."
    )
    choice = choice_of(text, held_of(), "auto")
    assert choice is not None and not choice.expression
