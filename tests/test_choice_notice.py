# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A choice of licences an input states in prose (roadmap item 91): the
reader of the statements (``choicenotice``), the decision on them
(``choiceanswer``), and ``detect()`` on real List texts.

The rows are made up after the real files of the measurement
(``working-docs/paper-notes/results-scancode-rules.md``): the kernel's dual
headers, dulwich, jszip, abbrev, Python's documentation examples, a Debian
copyright file, and the MPL's own Exhibit A."""
# pylint: disable=missing-function-docstring

from pathlib import Path

import pytest
from choice_helpers import GPL, KERNEL, held_of
from conftest import GivenWarnings
from template_texts import long_text, template_texts_db

from licenseid.choiceanswer import CHOICE_SCORE, STATED_SCORE, Held, choice_of
from licenseid.choicematch import list_name
from licenseid.choicenotice import CHOICE_PHRASES, choice_statements
from licenseid.choiceoffer import UNREAD, offer_of
from licenseid.detector import LicenseDetector
from licenseid.types import DetectOptions

# One sentence of each row of CHOICE_PHRASES, a name of no licence in it.
PHRASE_ROWS = {
    "choice of two": "This software is offered under a choice of two licences.",
    "either of": "This library may be used under either of the following licenses.",
    "dual licensed": "This software is dual-licensed under the ISC and MIT licenses.",
    "dual pair": "This file is released under a dual BSD/GPLv2 license.",
    "either licence": "You may use this code under either license.",
    "under either of": "This software is licensed under either of X or Y.",
    "alternatively": "Alternatively, this software may be distributed under X.",
    "choose to be licensed": "You may choose to be licensed under the terms of X.",
    "or when separate": "This program is free software; you can use it under "
    "X; or, when distributed separately from the Linux kernel, under Y.",
    "may also be": "This header file may also be distributed under the terms of X.",
}


def test_every_phrase_has_a_row() -> None:
    assert set(PHRASE_ROWS) == set(CHOICE_PHRASES)


@pytest.mark.parametrize(("name", "text"), PHRASE_ROWS.items())
def test_each_phrase_states_a_choice(name: str, text: str) -> None:
    assert choice_statements(text), name


@pytest.mark.parametrize(
    "text",
    [
        "JSZip may be used under either license.",
        "NumPy may be used under the conditions of either of two licenses.",
        "JSZip is dual licensed. You may use it under the MIT license.",
        # Comment marks between the words of a phrase.
        "This software is available under a choice of one of two\n * licenses.",
    ],
)
def test_the_whole_work_as_subject(text: str) -> None:
    assert choice_statements(text)


@pytest.mark.parametrize(
    "text",
    [
        # A negation right before the phrase.
        "This software is not dual-licensed: MIT applies.",
        "This library isn't dual licensed.",
        # A part of the work as subject (Python's LICENSE, pandoc's templates).
        (
            "Examples, recipes, and other code in the documentation are dual "
            "licensed under the PSF License and the Zero-Clause BSD license."
        ),
        "The templates of this package are dual-licensed under GPL and BSD.",
        "Examples are dual licensed under the MIT and ISC licenses.",
        "Its documentation is dual licensed under CC-BY-4.0 and MIT.",
        "examples is dual licensed under the MIT and ISC licenses.",
        # A name takes a verb in the singular; a pronoun may name a part.
        "Plugins are dual licensed under the MIT and ISC licenses.",
        "JSZip are dual licensed under the MIT and ISC licenses.",
        # A name is a product's (a capital or digit after its first letter),
        # never a word of English.
        "The Documentation is dual licensed under the MIT and ISC licenses.",
        "The Logo may be used under either of two licenses, MIT or ISC.",
        "Windows Binaries may be used under either of two licenses, MIT or ISC.",
        "Nothing is dual licensed under the MIT and ISC licenses.",
        "Dulwich may be used under either license.",
        "This product includes libfoo. It is dual licensed under MIT and ISC.",
        # The work, not a part of it.
        "The example code is dual licensed under the ISC and MIT licenses.",
        "The bundled jQuery library is dual licensed under MIT and GPL.",
        # A name is capitalised: lower-case words are a part.
        "some files are dual licensed under the MIT and ISC licenses.",
        # Another verb: the choice is a part's.
        (
            "This software includes code from foo, which is dual licensed "
            "under the MIT and ISC licenses."
        ),
        # A negation or a past further back.
        "This project is no longer dual licensed.",
        "This project was previously dual licensed under MIT and Apache-2.0.",
        # "Alternatively" of no licence.
        "Alternatively, the library may be used without CMake.",
        # A version, not a licence: no phrase of a choice.
        f"under the {GPL}; either version 2, or (at your option) any later.",
    ],
)
def test_no_statement(text: str) -> None:
    assert not choice_statements(text)


def test_several_license_fields_state_no_choice() -> None:
    debian = (
        "Files: *\nLicense: GPL-2+\n\n"
        "Files: templates/*\nLicense: BSD-3-clause or GPL-2+\n\n"
        " This software is dual-licensed under the BSD and GPL licenses.\n"
    )
    assert not choice_statements(debian)
    assert choice_statements(debian.replace("License: GPL-2+\n", "", 1))


def test_past_eight_statements_none() -> None:
    sentence = "This software is dual licensed. "
    assert len(choice_statements(sentence * 8)) == 8
    assert not choice_statements(sentence * 9)


@pytest.mark.parametrize(
    "after",
    [
        f" The bundled readline is licensed under the {GPL} version 3.",
        " You must comply with both.",
        " Each file is subject to both licenses.",
        " Commercial users must use the ISC license.",
        " Commercial users should use ISC.",
        " Except for src/parser.c, which is GPL-2.0.",
        " Documentation: CC-BY-4.0.",
        " Thanks to all contributors.",
        " See COPYING; only the MIT license applies to src/.",
    ],
)
def test_a_next_sentence_of_terms_is_part_of_the_statement(after: str) -> None:
    # It may make the choice one of both, or limit it: the statement holds
    # it, and no reader reads past it.
    text = f"This software is dual licensed under MIT and ISC.{after}"
    assert choice_statements(text) == [text]
    assert choice_statements(f"{text}\n\nThanks.") == [text]


@pytest.mark.parametrize(
    "after",
    [
        " See COPYING for details.",
        " See LICENSE-MIT and LICENSE-ISC.",
        " Copyright 2020 The Authors.",
        "\n\nThe bundled readline is licensed under the GPL.",
        "\n *\n * Each file is subject to both licenses.",
        " You may use this software under either of the following licenses.",
    ],
)
def test_a_next_sentence_of_no_terms_is_not(after: str) -> None:
    # A pointer, a copyright line, another paragraph, or a statement of
    # its own.
    text = "This software is dual licensed under MIT and ISC."
    assert text in choice_statements(f"{text}{after}")


@pytest.mark.parametrize(
    "gap", [" ", "\n\n", "\n *\n * ", "\n#\n# "], ids=["space", "blank", "c", "hash"]
)
def test_the_next_sentence_past_a_blank_line(gap: str) -> None:
    text = (
        f"JSZip is dual licensed.{gap}At your choice you may use it under the "
        "MIT license or the GPLv3 license.\n\nThe MIT License"
    )
    (statement,) = choice_statements(text)
    assert statement.endswith("GPLv3 license.")


def test_alternatively_holds_the_sentence_before() -> None:
    text = (
        f"This software may be distributed under the terms of the {GPL} "
        "version 2.\n\nAlternatively, this software may be distributed under "
        "the terms of the BSD license.\n\nSee README."
    )
    (statement,) = choice_statements(text)
    assert statement.startswith("This software may be distributed under")
    assert statement.endswith("BSD license.")


ALT = "Alternatively, this software may be distributed under the BSD license."


@pytest.mark.parametrize(
    "before",
    [
        "The bundled getopt.c is licensed under the GPL version 2.",
        "Portions of this file are covered by the GPL version 2.",
        "This file incorporates work covered by the GPL version 2.",
        "See the file COPYING.",
    ],
)
def test_alternatively_holds_no_sentence_of_a_part(before: str) -> None:
    # The sentence before grants no licence of the work: it stands for the
    # licence never read, and its own is offered by none.
    (statement,) = choice_statements(f"{before}\n\n{ALT}")
    assert offer_of(statement) == [f"{UNREAD} {before}", "the BSD license"]


@pytest.mark.parametrize(
    "text",
    [
        (
            "This repository holds third-party components:\n\nTokio Util is "
            "dual licensed under MIT or Apache-2.0."
        ),
        "Usage: this crate wraps Ring. Ring is dual licensed under MIT or Apache-2.0.",
        (
            "Example Project uses Hyper Rustls. Hyper Rustls is dual licensed "
            "under MIT or Apache-2.0."
        ),
        (
            "This product includes Sizzle. Sizzle is dual licensed under MIT or "
            "Apache-2.0."
        ),
        (
            "Acknowledgements\n\nlibfoo\n\nLibfoo is dual licensed under MIT or "
            "Apache-2.0."
        ),
        (
            "This package includes version 2.1.0 of Sizzle. Sizzle is dual "
            "licensed under MIT or Apache-2.0."
        ),
        (
            "This product includes libfoo. The library is dual licensed under MIT "
            "or Apache-2.0."
        ),
        (
            "Third party code:\n\nThe source code is dual licensed under MIT or "
            "Apache-2.0."
        ),
        # A name or "the" work after any sentence: maybe a part.
        "JSZip makes zip files. JSZip is dual licensed under MIT or Apache-2.0.",
        "This app is built with jQuery. jQuery is dual licensed under MIT or GPL.",
        "MyApp: Apache-2.0.\n\njQuery is dual licensed under MIT or GPL-2.0.",
        "MyApp is a tool built with jQuery\n\njQuery is dual licensed under MIT.",
        # Past the opening of the input, even after copyright lines only.
        "Copyright 2020 Foo\n" * 40 + "\nJSZip is dual licensed under MIT or ISC.",
        (
            "This product is powered by libfoo, which is great.\n\nThe library "
            "is dual licensed under MIT or Apache-2.0."
        ),
        "This software used to be dual licensed under MIT or Apache-2.0.",
        "This software is to be dual licensed under MIT or Apache-2.0.",
    ],
)
def test_a_part_or_another_time_states_no_choice(text: str) -> None:
    assert not choice_statements(text)


@pytest.mark.parametrize(
    "text",
    [
        "JSZip is dual licensed under MIT or Apache-2.0.",
        "# JSZip\n\nJSZip is dual licensed under MIT or Apache-2.0.",
        "Copyright 2020 Foo\n" * 3 + "\nJSZip is dual licensed under MIT or ISC.",
        "Copyright (c) 2020 The Authors.\nNumPy is dual licensed under MIT or ISC.",
        # "This software" is the work, whatever the words before say.
        (
            "This repository holds third-party code.\n\nThis software is dual "
            "licensed under MIT or Apache-2.0."
        ),
    ],
)
def test_a_name_not_taken_in_is_the_work(text: str) -> None:
    assert len(choice_statements(text)) == 1


def test_alternatively_first_holds_nothing_before() -> None:
    assert [line.lstrip("\n *") for line in choice_statements(f"\n * {ALT}")] == [ALT]


@pytest.mark.parametrize(
    "goes_on",
    [
        "Licensed under the MIT and GPLv3 licenses.",
        "Either of them may be used: MIT or GPLv3.",
        "This software may be used under the MIT or GPLv3 license.",
    ],
)
def test_the_next_sentence_goes_on(goes_on: str) -> None:
    (statement,) = choice_statements(f"JSZip is dual licensed. {goes_on}")
    assert statement.endswith(goes_on)


def test_a_next_sentence_with_no_end_runs_to_the_reach() -> None:
    text = "JSZip is dual licensed. You may use it under the MIT license"
    assert choice_statements(text) == [text]


def test_a_statement_holds_the_next_sentence() -> None:
    # The phrase is in the first sentence, the licence in the next.
    assert "GPL) Version 2" in choice_statements(KERNEL)[0]


@pytest.mark.parametrize(
    ("held", "expected"),
    [
        (("ISC", "MIT"), "ISC OR MIT"),
        (("MIT",), ""),  # half a choice: none
        (("ISC", "MIT", "X11"), None),  # three: the tiers' answer stands
        ((), None),
    ],
)
def test_the_parties_are_the_held_texts(
    held: tuple[str, ...], expected: str | None
) -> None:
    text = "This software is dual-licensed under the ISC and MIT licenses."
    choice = choice_of(text, held_of(*held), "auto")
    if expected is None:
        assert choice is None
    else:
        assert choice is not None and choice.expression == expected


def test_the_evidence_is_the_text() -> None:
    text = "This software is dual-licensed under the ISC and MIT licenses."
    choice = choice_of(text, held_of("ISC", "MIT"), "auto")
    assert choice is not None and choice.evidence.get("value") == text


def test_a_text_the_statement_does_not_name_is_a_part() -> None:
    text = "JSZip is dual licensed under the MIT and GPLv3 licenses."
    assert choice_of(text, held_of("Apache-2.0", "MIT"), "auto") is None
    # "the licenses below" points at the two texts held.
    pointed = "This software is dual licensed under the licenses below."
    choice = choice_of(pointed, held_of("ISC", "MIT"), "auto")
    assert choice is not None and choice.expression == "ISC OR MIT"


XEN = (
    "This program is free software; you can redistribute it under the terms "
    f"of the {GPL} version 2; or, when distributed separately from the Linux "
    "kernel, subject to the following license:\n *\n"
)


@pytest.mark.parametrize(
    ("text", "held", "expected"),
    [
        (XEN, ("MIT",), "MIT OR GPL-2.0-only"),
        # ... but at its end, the one text after it.
        (XEN, ("MIT", "ISC"), None),
        (XEN.replace("license:", "terms."), ("MIT",), None),
        (
            XEN.replace("the following license", "the license below"),
            ("MIT",),
            "MIT OR GPL-2.0-only",
        ),
        # Not at its end: no text after it.
        (
            "This software is dual licensed under the following license, or ISC.",
            ("MIT", "ISC"),
            None,
        ),
        (
            XEN.replace("the following license", "the MIT license below"),
            ("MIT",),
            "MIT OR GPL-2.0-only",
        ),
    ],
)
def test_a_statement_ends_by_pointing_at_one_text(
    text: str, held: tuple[str, ...], expected: str | None
) -> None:
    choice = choice_of(text, held_of(*held), "auto")
    assert (choice.expression if choice else None) == expected


def test_a_word_of_the_id_names_it() -> None:
    text = KERNEL.replace("the BSD license below", "the OpenIB.org BSD license")
    choice = choice_of(text, held_of("BSD-3-Clause"), "auto")
    assert choice is not None and choice.expression == "BSD-3-Clause OR GPL-2.0-only"
    clause = text.replace("OpenIB.org BSD", "OpenIB.org Clause")  # a form word
    assert choice_of(clause, held_of("BSD-3-Clause"), "auto") is None


@pytest.mark.parametrize(
    ("text", "held", "named"),
    [
        ("dual licensed under CC0 and MIT.", ("CC0-1.0", "MIT"), True),
        ("dual licensed under GPLv3 and MIT.", ("GPL-3.0-only", "MIT"), True),
        # The List name up to its version.
        (
            "dual licensed under the Mozilla Public License, version 2, and MIT.",
            ("MPL-2.0",),
            True,
        ),
        (
            "dual licensed under the GNU Lesser General Public\n * License and MIT.",
            ("LGPL-2.1-only",),
            True,
        ),
        # A whole word: "Mitchell" is no MIT, "iSCSI" no ISC.
        ("dual licensed by Mitchell under the ISC license.", ("MIT",), False),
        ("dual licensed for iSCSI under the MIT license.", ("ISC",), False),
        # A form word names nothing.
        (
            "dual licensed under the 3-Clause and MIT licenses.",
            ("BSD-3-Clause",),
            False,
        ),
    ],
)
def test_a_text_is_named(text: str, held: tuple[str, ...], named: bool) -> None:
    choice = choice_of(f"This software is {text}", held_of(*held, "X11"), "auto")
    # X11, never named, keeps every row from answering: only the gate speaks.
    assert choice is None
    one = choice_of(f"This software is {text}", held_of(*held), "auto")
    assert (one is not None) is named


def test_one_party_refuses() -> None:
    text = "This software is dual-licensed under the ISC and MIT licenses."
    choice = choice_of(text, held_of("MIT"), "auto")
    assert choice is not None and not choice.expression


def test_no_statement_asks_no_texts() -> None:
    def ids() -> list[str]:
        raise AssertionError("asked")

    held = Held(ids, lambda *_: False, lambda _id: "")
    assert choice_of("MIT License", held, "auto") is None


def test_a_statement_quoted_from_a_held_text_is_none() -> None:
    text = "Alternatively, the contents of this file may be used under the MPL."
    assert choice_of(text, held_of("MPL-1.1", quoted=True), "auto") is None
    choice = choice_of(text, held_of("MPL-1.1"), "auto")
    assert choice is not None and not choice.expression


def test_a_gnu_grant_of_the_statement_is_a_party(given: GivenWarnings) -> None:
    choice = choice_of(KERNEL, held_of("BSD-3-Clause"), "auto")
    assert choice is not None
    assert choice.expression == "BSD-3-Clause OR GPL-2.0-only"
    assert choice.guessed == "GPL-2.0-only"
    assert choice.score == CHOICE_SCORE
    assert not given.take()  # choice_of decides; the detector warns


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        ("Version 2 or (at your option) any later version", "GPL-2.0-or-later"),
        ("Version 2 only", "GPL-2.0-only"),
    ],
)
def test_a_stated_form_is_no_guess(words: str, expected: str) -> None:
    text = KERNEL.replace("Version 2", words)
    choice = choice_of(text, held_of("BSD-3-Clause"), "auto")
    assert choice is not None
    assert choice.expression == f"BSD-3-Clause OR {expected}"
    assert (choice.guessed, choice.score) == ("", STATED_SCORE)


def test_the_or_later_option_sets_an_unstated_form() -> None:
    choice = choice_of(KERNEL, held_of("BSD-3-Clause"), "or-later")
    assert choice is not None
    assert choice.expression == "BSD-3-Clause OR GPL-2.0-or-later"


def test_two_gnu_parties_give_no_opinion() -> None:
    text = KERNEL.replace("or the BSD license below", f"or the {GPL} version 3")
    assert choice_of(text, held_of(), "auto") is None
    assert choice_of(text, held_of("GPL-2.0-only", "GPL-3.0-only"), "auto") is None


def test_a_held_gnu_text_wins_over_the_grant() -> None:
    # The text's version, its form read from the notice ("Version 2": -only)
    choice = choice_of(KERNEL, held_of("BSD-3-Clause", "GPL-2.0-or-later"), "auto")
    assert choice is not None
    assert choice.expression == "BSD-3-Clause OR GPL-2.0-only"


def test_a_held_gnu_text_of_another_version_is_not_offered() -> None:
    assert choice_of(KERNEL, held_of("BSD-3-Clause", "GPL-3.0-only"), "auto") is None


IDS = (
    "BSD-2-Clause",
    "BSD-3-Clause",
    "GPL-2.0-only",
    "GPL-2.0-or-later",
    "ISC",
    "MIT",
    "MPL-1.1",
    "WTFPL",
)


@pytest.fixture(name="detector", scope="module")
def _detector(tmp_path_factory: pytest.TempPathFactory) -> LicenseDetector:
    return LicenseDetector(str(template_texts_db(tmp_path_factory.mktemp("c"), IDS)))


def _answer(detector: LicenseDetector, text: str) -> list[str]:
    return [r["expression"] for r in detector.detect(text=text)]


def test_detect_two_texts_and_a_statement(detector: LicenseDetector) -> None:
    text = (
        "This software is dual-licensed under the ISC and MIT licenses.\n\n"
        f"{long_text('ISC')}\n\n{long_text('MIT')}"
    )
    (result,) = detector.detect(text=text)
    assert result["expression"] == "ISC OR MIT"
    assert result["texts"] == ["ISC", "MIT"]
    assert not result["exact"]


def test_detect_half_a_choice_is_none(detector: LicenseDetector) -> None:
    text = (
        "This software is dual-licensed under the ISC and MIT licenses.\n\n"
        f"{long_text('MIT')}"
    )
    assert not _answer(detector, text)
    assert _answer(detector, long_text("MIT")) == ["MIT"]


def test_detect_the_kernel_header(
    detector: LicenseDetector, given: GivenWarnings
) -> None:
    text = f"{KERNEL}\n{long_text('BSD-3-Clause')}"
    assert _answer(detector, text)[:1] == ["BSD-3-Clause OR GPL-2.0-only"]
    assert "variant not stated" in given.conditions()


def test_detect_the_mpl_text_alone(detector: LicenseDetector) -> None:
    # Its Exhibit A says "Alternatively, the contents of this file may be
    # used under the terms of the _____ license": no choice of the input.
    assert _answer(detector, long_text("MPL-1.1"))[:1] == ["MPL-1.1"]


def test_detect_a_part_of_the_work_is_no_choice(detector: LicenseDetector) -> None:
    text = (
        "The examples of this package are dual licensed under the MIT and "
        f"ISC licenses.\n\n{long_text('MIT')}"
    )
    assert _answer(detector, text)[:1] == ["MIT"]


def test_detect_a_gnu_licence_of_a_part_is_no_party(
    detector: LicenseDetector,
) -> None:
    text = (
        "This software is dual licensed under the ISC and MIT licenses. The "
        f"bundled readline is licensed under the {GPL} version 2.\n\n"
        f"{long_text('MIT')}"
    )
    assert not _answer(detector, text)  # half of the choice: none


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        ({"exclude": ["MIT"]}, []),  # the other is half a choice: none
        ({"exclude": ["mit"]}, []),
        ({"exclude": ["X11"]}, ["ISC OR MIT"]),
        ({"only_spdx": False}, ["ISC OR MIT"]),
    ],
)
def test_detect_a_filter_takes_a_party_out(
    detector: LicenseDetector, options: DetectOptions, expected: list[str]
) -> None:
    text = (
        "This software is dual-licensed under the ISC and MIT licenses.\n\n"
        f"{long_text('ISC')}\n\n{long_text('MIT')}"
    )
    result = detector.detect(text=text, **options)
    assert [r["expression"] for r in result] == expected


def test_detect_a_third_party_notice_is_no_choice(
    detector: LicenseDetector,
) -> None:
    text = (
        f"{long_text('BSD-2-Clause')}\n\nThird-party software\n\nJSZip is dual "
        f"licensed under the MIT and GPLv3 licenses.\n\n{long_text('MIT')}"
    )
    assert "OR" not in " ".join(_answer(detector, text))


def test_detect_alternatively_after_a_gnu_grant(
    detector: LicenseDetector, given: GivenWarnings
) -> None:
    text = (
        f"This software may be distributed under the terms of the {GPL} "
        "version 2 as published by the Free Software Foundation.\n\n"
        "Alternatively, this software may be distributed under the terms of "
        f"the BSD license.\n\n{long_text('BSD-3-Clause')}"
    )
    assert _answer(detector, text)[:1] == ["BSD-3-Clause OR GPL-2.0-only"]
    assert "variant not stated" in given.conditions()


def test_the_list_name_is_the_database_s(detector: LicenseDetector) -> None:
    # The fixture's rows have made-up names: the name rule's rows are above.
    assert list_name(detector.db, "MPL-1.1") == "Name MPL-1.1"
    assert list_name(detector.db, "NOT-A-LICENSE") == ""


def test_detect_reads_a_file(detector: LicenseDetector, tmp_path: Path) -> None:
    path = tmp_path / "LICENSE"
    path.write_text(
        "This software is dual licensed under the MIT and WTFPL licenses.\n\n"
        f"{long_text('MIT')}\n\n{long_text('WTFPL')}",
        encoding="utf-8",
    )
    assert [r["expression"] for r in detector.detect(file_path=path)] == [
        "MIT OR WTFPL"
    ]
