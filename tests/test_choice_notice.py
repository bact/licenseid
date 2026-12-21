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

from collections.abc import Callable
from pathlib import Path

import pytest
from conftest import GivenWarnings
from template_texts import long_text, template_texts_db

from licenseid.choiceanswer import CHOICE_SCORE, STATED_SCORE, choice_of
from licenseid.choicenotice import CHOICE_PHRASES, choice_statements
from licenseid.detector import LicenseDetector
from licenseid.types import DetectOptions

GPL = "GNU General Public License"

# The kernel's: "a choice of one of two licenses ... or the BSD license below".
KERNEL = (
    "This software is available to you under a choice of one of two\n"
    " * licenses.  You may choose to be licensed under the terms of the "
    f"{GPL}\n * (GPL) Version 2, available from the file COPYING in the main\n"
    " * directory of this source tree, or the BSD license below:\n"
)

# One sentence of each row of CHOICE_PHRASES, a name of no licence in it.
PHRASE_ROWS = {
    "choice of two": "This software is offered under a choice of two licences.",
    "either of": "This library may be used under either of the following licenses.",
    "dual licensed": "This software is dual-licensed under the ISC and MIT licenses.",
    "dual pair": "This file is released under a dual BSD/GPLv2 license.",
    "either licence": "You may use this code under either license.",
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
        "Dulwich may be used under either license.",
        "Dulwich may be used under the conditions of either of two licenses.",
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


def test_a_sentence_that_names_its_licences_ends_the_statement() -> None:
    text = (
        "This software is dual licensed under MIT and Apache-2.0. The bundled "
        f"readline is licensed under the {GPL} version 3."
    )
    assert choice_statements(text) == [
        "This software is dual licensed under MIT and Apache-2.0."
    ]


def test_a_next_sentence_of_a_part_is_none() -> None:
    text = (
        "This software is dual licensed. The bundled readline is licensed "
        f"under the {GPL} version 3."
    )
    assert choice_statements(text) == ["This software is dual licensed."]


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


def test_a_statement_holds_the_next_sentence() -> None:
    # The phrase is in the first sentence, the licence in the next.
    assert "GPL) Version 2" in choice_statements(KERNEL)[0]


def _never(_statement: str, _ids: list[str]) -> bool:
    return False


def _held(*ids: str) -> Callable[[], list[str]]:
    return lambda: list(ids)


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
    choice = choice_of(text, _held(*held), _never, False, "auto")
    if expected is None:
        assert choice is None
    else:
        assert choice is not None and choice.expression == expected


def test_the_evidence_is_the_text() -> None:
    text = "This software is dual-licensed under the ISC and MIT licenses."
    choice = choice_of(text, _held("ISC", "MIT"), _never, False, "auto")
    assert choice is not None and choice.evidence.get("value") == text


def test_a_text_the_statement_does_not_name_is_a_part() -> None:
    text = "JSZip is dual licensed under the MIT and GPLv3 licenses."
    assert choice_of(text, _held("Apache-2.0", "MIT"), _never, False, "auto") is None
    pointed = "This software is dual licensed under the licenses below."
    choice = choice_of(pointed, _held("ISC", "MIT"), _never, False, "auto")
    assert choice is not None and choice.expression == "ISC OR MIT"


def test_a_word_of_the_id_names_it() -> None:
    text = KERNEL.replace("the BSD license below", "the OpenIB.org BSD license")
    choice = choice_of(text, _held("BSD-3-Clause"), _never, False, "auto")
    assert choice is not None and choice.expression == "BSD-3-Clause OR GPL-2.0-only"
    clause = text.replace("OpenIB.org BSD", "OpenIB.org Clause")  # a form word
    assert choice_of(clause, _held("BSD-3-Clause"), _never, False, "auto") is None


def test_one_party_refuses() -> None:
    text = "This software is dual-licensed under the ISC and MIT licenses."
    choice = choice_of(text, _held("MIT"), _never, False, "auto")
    assert choice is not None and not choice.expression


def test_no_statement_asks_no_texts() -> None:
    def held() -> list[str]:
        raise AssertionError("asked")

    assert choice_of("MIT License", held, _never, False, "auto") is None


def test_a_statement_quoted_from_a_held_text_is_none() -> None:
    text = "Alternatively, the contents of this file may be used under the MPL."
    assert choice_of(text, _held("MPL-1.1"), lambda *_: True, False, "auto") is None
    choice = choice_of(text, _held("MPL-1.1"), _never, False, "auto")
    assert choice is not None and not choice.expression


def test_a_gnu_grant_of_the_statement_is_a_party(given: GivenWarnings) -> None:
    choice = choice_of(KERNEL, _held("BSD-3-Clause"), _never, False, "auto")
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
    choice = choice_of(text, _held("BSD-3-Clause"), _never, False, "auto")
    assert choice is not None
    assert choice.expression == f"BSD-3-Clause OR {expected}"
    assert (choice.guessed, choice.score) == ("", STATED_SCORE)


def test_the_or_later_option_sets_an_unstated_form() -> None:
    choice = choice_of(KERNEL, _held("BSD-3-Clause"), _never, False, "or-later")
    assert choice is not None
    assert choice.expression == "BSD-3-Clause OR GPL-2.0-or-later"


def test_two_gnu_parties_give_no_opinion() -> None:
    text = KERNEL.replace("or the BSD license below", f"or the {GPL} version 3")
    assert choice_of(text, _held(), _never, False, "auto") is None
    assert (
        choice_of(text, _held("GPL-2.0-only", "GPL-3.0-only"), _never, False, "auto")
        is None
    )


def test_a_held_gnu_text_wins_over_the_grant() -> None:
    choice = choice_of(
        KERNEL, _held("BSD-3-Clause", "GPL-3.0-only"), _never, False, "auto"
    )
    assert choice is not None
    assert choice.expression == "BSD-3-Clause OR GPL-3.0-only"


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
