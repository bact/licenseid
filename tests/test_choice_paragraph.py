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

from licenseid.choiceanswer import choice_of
from licenseid.choicenotice import choice_statements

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
        # A part's grant is no grant of the work.
        f"The bundled getopt.c is licensed under the MIT license.\n\n{DUAL}",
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
