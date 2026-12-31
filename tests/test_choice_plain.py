# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A choice in plain words, "licensed under A or B", with no "dual" or
"alternatively" (roadmap item 91): ``detect()`` answers both licences, never
one of them. The shapes are those of READMEs of Rust's packages (itertools,
bencher, bit-set, ndarray-stats, getrandom, rand_mt); the names are made up."""
# pylint: disable=missing-function-docstring

import time

import pytest
from conftest import GivenWarnings
from template_texts import template_texts_db
from timing import slack

from licenseid.choicenotice import choice_statements
from licenseid.choiceoffer import names
from licenseid.detector import LicenseDetector

IDS = ("Apache-2.0", "BSD-3-Clause", "GPL-2.0-only", "ISC", "MIT")
PAIR = "Apache-2.0 OR MIT"
APACHE = "the Apache License, Version 2.0"
AT = "http://www.apache.org/licenses/LICENSE-2.0"
MIT_AT = "http://opensource.org/licenses/MIT"
#: The notice of itertools and its kin, two paragraphs.
RUST = (
    "Dual-licensed {why} the Rust project.\n\n"
    f"Licensed under the Apache License, Version 2.0\n{{a}}{AT}{{z}} or the MIT "
    f"license\n{{a}}{MIT_AT}{{z}}, at your\noption. {{terms}}\n"
)
TERMS = (
    "This file may not be copied, modified, or distributed\n"
    "except according to those terms."
)


@pytest.fixture(name="detector", scope="module")
def _detector(tmp_path_factory: pytest.TempPathFactory) -> LicenseDetector:
    return LicenseDetector(str(template_texts_db(tmp_path_factory.mktemp("p"), IDS)))


def _answer(detector: LicenseDetector, text: str) -> str:
    """The answer at the CLI's default threshold, or an empty string."""
    found = detector.detect(text=text)
    return found[0]["expression"] or "" if found and found[0]["score"] >= 0.85 else ""


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "This software is available under the MIT license or the ISC license.",
            "ISC OR MIT",
        ),
        ("Licensed under Apache 2.0 or MIT.", PAIR),
        ("Licensed under MIT or Apache-2.0 at your option", PAIR),
        (f"Licensed under {APACHE}, or the MIT\nlicense, at your option.", PAIR),
        (f"This library is released under {APACHE} or under the MIT license.", PAIR),
        (
            f"Distributed under the terms of either the MIT license or {APACHE}.",
            PAIR,
        ),
        (f"Licensed under the terms of either of {APACHE} or MIT license.", PAIR),
        (f"# Licensed under {APACHE}\n# or the MIT license.\n", PAIR),
    ],
    ids=[
        "available",
        "short",
        "no-stop",
        "comma",
        "or-under",
        "either",
        "either-of",
        "comment",
    ],
)
def test_a_plain_choice_answers_both(
    detector: LicenseDetector, text: str, expected: str
) -> None:
    assert _answer(detector, text) == expected


def test_a_gnu_licence_named_with_its_version(
    detector: LicenseDetector, given: GivenWarnings
) -> None:
    text = "This software is available under the GPL version 2 or the MIT license."
    assert _answer(detector, text) == "GPL-2.0-only OR MIT"
    assert len(given.lines().splitlines()) == 1  # its form is a guess, said once


@pytest.mark.parametrize("heading", ["## License", "License\n=======", ""])
@pytest.mark.parametrize("marks", [("", ""), ("<", ">")], ids=["bare", "angle"])
@pytest.mark.parametrize(
    "why", ["to be compatible with", "for compatibility with", "just like"]
)
@pytest.mark.parametrize(
    "terms",
    [
        TERMS,
        "You may not use this project except in\ncompliance with those terms.",
        "",
    ],
    ids=["may-not-be-copied", "may-not-use", "no-terms"],
)
def test_the_notice_of_rusts_packages(
    detector: LicenseDetector,
    heading: str,
    marks: tuple[str, str],
    why: str,
    terms: str,
) -> None:
    """Half of it was the answer (``Apache-2.0``) up to 0.11.2."""
    notice = RUST.format(why=why, a=marks[0], z=marks[1], terms=terms)
    page = f"# Foo-kit\n\nExtra tools.\n\n{heading}\n\n{notice}"
    assert _answer(detector, page) == PAIR


def test_an_address_in_the_brackets_of_a_file_stays_with_it(
    detector: LicenseDetector,
) -> None:
    """Rust's list, whose items hold a file or an address, reads as before."""
    text = (
        "The `foo` library is distributed under either of\n\n"
        f" * Apache License, Version 2.0, ([LICENSE-APACHE](LICENSE-APACHE) or {AT})\n"
        f" * MIT license ([LICENSE-MIT](LICENSE-MIT) or {MIT_AT})\n\n"
        "at your option.\n"
    )
    assert _answer(detector, f"# Foo\n\n## License\n\n{text}\nMore words.\n") == PAIR


def test_a_sentence_of_two_phrases_is_one_statement() -> None:
    text = "This software is licensed under either of the MIT license or ISC."
    assert len(choice_statements(text)) == 1


@pytest.mark.parametrize(
    "text",
    [
        # Versions of one licence, or no second one.
        "Licensed under the GPL version 2 or any later version.",
        "Licensed under the GNU GPL version 2 or (at your option) any later version.",
        "Licensed under the MIT license or similar terms.",
        "Licensed under the MIT license, without warranties, express or implied.",
        "Licensed under the MIT license. Use it or the ISC license.",
        # Not the work, or not now.
        "The bundled zlib is licensed under the MIT license or the ISC license.",
        "Contributions are licensed under the MIT license or the ISC license.",
        "This software is not available under the MIT license or the ISC license.",
        "This software was released under the MIT license or the ISC license.",
        "This software requires code licensed under the MIT license or ISC.",
        "If this software is licensed under the MIT license or the ISC license, go.",
    ],
)
def test_no_plain_choice_is_read(text: str) -> None:
    assert choice_statements(text) == []


@pytest.mark.parametrize(
    "rest",
    [
        ", except for the fonts.",
        " for non-commercial use.",
        ". You must comply with both licenses.",
        ". The fonts are under the OFL.",
        " or the Apache License 2.0.",
    ],
)
def test_a_choice_with_more_to_it_gives_no_answer(
    detector: LicenseDetector, rest: str
) -> None:
    text = "This software is available under the MIT license or the ISC license"
    assert _answer(detector, text + rest) == ""


def test_a_name_of_several_licences_gives_no_half(detector: LicenseDetector) -> None:
    """ "the BSD license" is no one licence: ``MIT`` up to 0.11.2."""
    text = "This software is available under the MIT license or the BSD license."
    assert _answer(detector, text) == ""


@pytest.mark.parametrize(
    ("tail", "expected"),
    [
        (f" MIT {MIT_AT} or ISC <{AT}>.", ["MIT", "ISC"]),
        (f" MIT: {MIT_AT}, or ISC", ["MIT", "ISC"]),
    ],
)
def test_an_address_is_no_part_of_a_name(tail: str, expected: list[str]) -> None:
    assert names(tail) == expected


@pytest.mark.parametrize(
    "piece",
    ["licensed under MIT ", "licensed under MIT or ", "licensed under " + "a b " * 9],
    ids=["pairs", "or", "words"],
)
def test_the_phrase_costs_no_more_than_its_length(piece: str) -> None:
    text = piece * (100_000 // len(piece))
    started = time.monotonic()
    choice_statements(text)
    assert time.monotonic() - started < slack(3.0)
