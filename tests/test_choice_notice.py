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
from conftest import GivenWarnings
from template_texts import long_text, template_texts_db

from licenseid.choiceanswer import CHOICE_SCORE, STATED_SCORE, Held, choice_of
from licenseid.choicematch import list_name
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
    assert choice_statements(f"{before}\n\n{ALT}") == [ALT]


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


# The List names the rows below use (``Held.name``).
NAMES = {
    "Apache-2.0": "Apache License 2.0",
    "ISC": "ISC License",
    "MIT": "MIT License",
    "Zlib": "zlib License",
    "BSD-3-Clause": 'BSD 3-Clause "New" or "Revised" License',
    "CC0-1.0": "Creative Commons Zero v1.0 Universal",
    "LGPL-2.1-only": "GNU Lesser General Public License v2.1 only",
    "MPL-2.0": "Mozilla Public License 2.0",
}


def _held(*ids: str, quoted: bool = False) -> Held:
    return Held(
        lambda: list(ids), lambda *_: quoted, lambda lic_id: NAMES.get(lic_id, "")
    )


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
    choice = choice_of(text, _held(*held), False, "auto")
    if expected is None:
        assert choice is None
    else:
        assert choice is not None and choice.expression == expected


def test_the_evidence_is_the_text() -> None:
    text = "This software is dual-licensed under the ISC and MIT licenses."
    choice = choice_of(text, _held("ISC", "MIT"), False, "auto")
    assert choice is not None and choice.evidence.get("value") == text


def test_a_text_the_statement_does_not_name_is_a_part() -> None:
    text = "JSZip is dual licensed under the MIT and GPLv3 licenses."
    assert choice_of(text, _held("Apache-2.0", "MIT"), False, "auto") is None
    # "below" and "following" point at no licence in particular ...
    pointed = "This software is dual licensed under the licenses below."
    assert choice_of(pointed, _held("ISC", "MIT"), False, "auto") is None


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
    choice = choice_of(text, _held(*held), False, "auto")
    assert (choice.expression if choice else None) == expected


def test_a_word_of_the_id_names_it() -> None:
    text = KERNEL.replace("the BSD license below", "the OpenIB.org BSD license")
    choice = choice_of(text, _held("BSD-3-Clause"), False, "auto")
    assert choice is not None and choice.expression == "BSD-3-Clause OR GPL-2.0-only"
    clause = text.replace("OpenIB.org BSD", "OpenIB.org Clause")  # a form word
    assert choice_of(clause, _held("BSD-3-Clause"), False, "auto") is None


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
    choice = choice_of(f"This software is {text}", _held(*held, "X11"), False, "auto")
    # X11, never named, keeps every row from answering: only the gate speaks.
    assert choice is None
    one = choice_of(f"This software is {text}", _held(*held), False, "auto")
    assert (one is not None) is named


def test_one_party_refuses() -> None:
    text = "This software is dual-licensed under the ISC and MIT licenses."
    choice = choice_of(text, _held("MIT"), False, "auto")
    assert choice is not None and not choice.expression


def test_no_statement_asks_no_texts() -> None:
    def ids() -> list[str]:
        raise AssertionError("asked")

    held = Held(ids, lambda *_: False, lambda _id: "")
    assert choice_of("MIT License", held, False, "auto") is None


def test_a_statement_quoted_from_a_held_text_is_none() -> None:
    text = "Alternatively, the contents of this file may be used under the MPL."
    assert choice_of(text, _held("MPL-1.1", quoted=True), False, "auto") is None
    choice = choice_of(text, _held("MPL-1.1"), False, "auto")
    assert choice is not None and not choice.expression


def test_a_gnu_grant_of_the_statement_is_a_party(given: GivenWarnings) -> None:
    choice = choice_of(KERNEL, _held("BSD-3-Clause"), False, "auto")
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
    choice = choice_of(text, _held("BSD-3-Clause"), False, "auto")
    assert choice is not None
    assert choice.expression == f"BSD-3-Clause OR {expected}"
    assert (choice.guessed, choice.score) == ("", STATED_SCORE)


def test_the_or_later_option_sets_an_unstated_form() -> None:
    choice = choice_of(KERNEL, _held("BSD-3-Clause"), False, "or-later")
    assert choice is not None
    assert choice.expression == "BSD-3-Clause OR GPL-2.0-or-later"


def test_two_gnu_parties_give_no_opinion() -> None:
    text = KERNEL.replace("or the BSD license below", f"or the {GPL} version 3")
    assert choice_of(text, _held(), False, "auto") is None
    assert choice_of(text, _held("GPL-2.0-only", "GPL-3.0-only"), False, "auto") is None


def test_a_held_gnu_text_wins_over_the_grant() -> None:
    # The text's version, its form read from the notice ("Version 2": -only)
    choice = choice_of(KERNEL, _held("BSD-3-Clause", "GPL-2.0-or-later"), False, "auto")
    assert choice is not None
    assert choice.expression == "BSD-3-Clause OR GPL-2.0-only"


def test_a_held_gnu_text_of_another_version_is_not_offered() -> None:
    assert (
        choice_of(KERNEL, _held("BSD-3-Clause", "GPL-3.0-only"), False, "auto") is None
    )


DUAL = "This software is dual licensed under "


@pytest.mark.parametrize(
    ("text", "held", "expected"),
    [
        # A licence after the offer is none of it.
        (
            f"{DUAL}MIT and Apache-2.0; parts are BSD-3-Clause.",
            ("BSD-3-Clause", "MIT"),
            None,
        ),
        (
            f"{DUAL}MIT or GPL-2.0, like the BSD code it came from.",
            ("BSD-3-Clause",),
            None,
        ),
        (
            f"{DUAL}the MIT license or the GPL, and it links against zlib.",
            ("MIT", "Zlib"),
            None,
        ),
        (
            (
                f"{DUAL}the MIT license or the Apache License 2.0, and includes "
                "code subject to the following license:"
            ),
            ("ISC", "MIT"),
            None,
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
        # The offer ends where another subject starts.
        (
            f"{DUAL}ISC or MIT except the Apache-2.0 parts.",
            ("ISC", "MIT"),
            "ISC OR MIT",
        ),
        # Words that name no licence ("the Dual License below").
        (
            f"{DUAL}ISC or MIT (see the Dual License below).",
            ("ISC", "MIT"),
            "ISC OR MIT",
        ),
        # One licence by two names ("Apache License", "Apache-2.0") is one.
        (f"{DUAL}MIT or the Apache License 2.0 (Apache-2.0).", ("MIT",), ""),
        # A GNU licence no text held or grant accounts for.
        (
            f"This library is dual licensed under the LGPL and the {GPL} version 2.",
            ("LGPL-2.1-only",),
            "",
        ),
        # Three licences offered: no opinion.
        (f"{DUAL}MIT, ISC or Apache-2.0.", ("ISC", "MIT"), None),
        (f"{DUAL}MIT, ISC or the GPL.", ("ISC", "MIT"), None),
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
    choice = choice_of(text, _held(*held), False, "auto")
    assert (choice.expression if choice else None) == expected


def test_an_exception_before_alternatively_is_no_party() -> None:
    text = (
        "This software may be distributed under the terms of the MIT license, "
        "except the BSD-licensed parser.\nAlternatively, this software may be "
        f"distributed under the terms of the {GPL} version 2."
    )
    assert choice_of(text, _held("BSD-3-Clause"), False, "auto") is None
    choice = choice_of(text, _held("MIT"), False, "auto")
    assert choice is not None and choice.expression == "MIT OR GPL-2.0-only"
    # In the sentence before, only the clause that grants.
    other = text.replace(", except the BSD-licensed parser", "; see Apache-2.0")
    choice = choice_of(other, _held("MIT"), False, "auto")
    assert choice is not None and choice.expression == "MIT OR GPL-2.0-only"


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
