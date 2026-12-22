# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""What before a stated choice of licences, or in its offer, gives no answer
(roadmap item 91): a third-party word before "This software", a mark of
later versions, a pointer or address above it, and the words before an
"Alternatively" (``choicelines.foreword``)."""
# pylint: disable=missing-function-docstring

from __future__ import annotations

import time

import pytest
from choice_helpers import DUAL, held_of
from timing import slack

from licenseid.choiceanswer import choice_of
from licenseid.choicelines import foreword
from licenseid.choicenotice import choice_statements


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


def test_a_foreword_reads_a_bounded_reach() -> None:
    # A long input before an "Alternatively" costs its last 100,000
    # characters only: the first line read is no title.
    text = "Foo driver\n" + "word word\n" * 20000 + "Alternatively, use ISC."
    words = foreword(text, text.index("Alternatively"))
    assert not words.startswith("Foo driver")
    assert len(words) <= 100_000
