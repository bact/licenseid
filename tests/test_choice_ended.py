# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A choice of licences that the input also ends is no answer
(``licenseid.choiceended``, roadmap item 91): "This project is dual-licensed
under MIT and Apache-2.0. ... As of version 2.0, it is under the GPL"."""
# pylint: disable=missing-function-docstring,redefined-outer-name

import time

import pytest
from template_texts import long_text, template_texts_db
from timing import slack

from licenseid.choiceended import ended
from licenseid.detector import LicenseDetector

CHOICE = (
    "This project is dual-licensed under the MIT License and the Apache"
    " License, Version 2.0."
)
PROSE = "It reads many small things from a file and shows them. " * 4
PAIR = "Apache-2.0 OR MIT"
IDS = {"mit", "isc", "apache-2.0", "gpl-3.0-only"}

ENDED = [
    "As of version 2.0, foo is licensed under the GPL-3.0-only.",
    "Starting with 2.0, the project is available under the ISC License.",
    "Since v2 the code is released under the ISC License.",
    "Foo is licensed under the ISC License as of version 3.",
    "### Since version 2\n\nLicensed under the ISC License.",
    "## From version 2.\n\nLicensed under the ISC License.",
    "Foo is now licensed under the ISC License.",
    "Foo is now only available under the ISC License.",
    "The project was relicensed under the ISC License in 2023.",
    "We changed the license to ISC in 2.0.",
    "This software is no longer dual-licensed.",
    "It is no longer licensed under the MIT License.",
    "It is no longer available under MIT.",
    "Update: we no longer use the Apache License.",
    "This no longer applies since version 2.0.",
    "The Apache License is no longer offered.",
    "This project is licensed under the ISC license.",
    "This project is licensed under the GPL-3.0-only.",
]
STANDS = [
    "The bundled font is licensed under the ISC license.",
    "Contributions are licensed under the MIT license.",
    "Python 2 is no longer supported.",
    "Support for version 1 is no longer provided under any circumstances.",
    "As of version 2.0, foo needs Python 3.8.",
    "Released in 2015.",
    "Foo now supports Windows.",
    "Versions before 2.0 are licensed under the ISC License.",
    "Before 2.0 it was released under the ISC License.",
    'Licensed under the Apache License, Version 2.0 (the "License").',
    "This project is licensed under the terms of either license.",
    "This project is licensed under Apache-2.0 or MIT.",
    "This project is licensed under the terms in LICENSE.",
    "## Since version 2\n\nFoo reads files.\n\nIt is licensed under these terms.",
]


@pytest.fixture(scope="module")
def detector(tmp_path_factory: pytest.TempPathFactory) -> LicenseDetector:
    folder = tmp_path_factory.mktemp("ended")
    ids = ("MIT", "ISC", "Apache-2.0", "GPL-3.0-only")
    return LicenseDetector(str(template_texts_db(folder, ids)))


def _ended(text: str) -> bool:
    return ended(text, [CHOICE], lambda word: word.lower() in IDS)


@pytest.mark.parametrize("said", ENDED)
def test_a_choice_ended(detector: LicenseDetector, said: str) -> None:
    assert _ended(f"{CHOICE}\n\n{said}")
    for prose in ("", PROSE):
        text = f"# Foo\n\n{prose}\n\n## License\n\n{CHOICE}\n\n{said}\n"
        assert all(" OR " not in r["expression"] for r in detector.detect(text=text))


@pytest.mark.parametrize("said", STANDS)
def test_a_choice_that_stands(detector: LicenseDetector, said: str) -> None:
    assert not _ended(f"{CHOICE}\n\n{said}")
    text = f"# Foo\n\n{PROSE}\n\n## License\n\n{CHOICE}\n\n{said}\n"
    assert detector.detect(text=text)[0]["expression"] == PAIR


def test_the_licence_from_then_on_answers(detector: LicenseDetector) -> None:
    text = f"# Foo\n\n{PROSE}\n\n## License\n\n{CHOICE}\n\n{ENDED[0]}\n"
    assert detector.detect(text=text)[0]["expression"] == "GPL-3.0-only"


@pytest.mark.parametrize(
    ("before", "expected"),
    [
        ("As of version 2.0, foo is licensed under the ISC License.", True),
        # A "may also be" after it is beside this grant (Linux's fuse.h).
        ("This program can be distributed under the terms of the GNU GPL.", False),
    ],
)
def test_a_sentence_before_the_choice(before: str, expected: bool) -> None:
    assert _ended(f"{before}\n\n{CHOICE}") is expected


def test_a_gnu_licence_offered_by_its_long_name() -> None:
    choice = "Dual-licensed under MIT and the GNU General Public License version 2."
    text = f"{choice}\n\nThis project is licensed under GPLv2 terms."
    assert not ended(text, [choice], lambda word: word.lower() in IDS)
    assert ended(text.replace("GPLv2", "BSD"), [choice], lambda word: False)


def test_a_choice_of_two_texts_held_that_has_ended(detector: LicenseDetector) -> None:
    texts = "\n\n".join(long_text(name) for name in ("MIT", "ISC"))
    choice = "This project is dual-licensed under the MIT and ISC licenses."
    text = f"{choice}\n\n{{}}\n\n{texts}\n"
    found = detector.detect(text=text.format("Foo reads files."))
    assert found[0]["expression"] == "ISC OR MIT"
    for result in detector.detect(text=text.format(ENDED[0])):
        assert " OR " not in result["expression"]


def test_a_long_sentence_is_no_heading() -> None:
    long = "Since version 2 " + "a very long line " * 4 + "goes here"
    assert not _ended(f"{CHOICE}\n\n{long}\n\nLicensed under the ISC License.")


@pytest.mark.parametrize(
    "part",
    ["no longer ", "licensed under ", "as of 1 ", "since version 2 ", "a. ", "\n\n"],
)
def test_the_time_is_linear(part: str) -> None:
    text = CHOICE + "\n\n" + part * (60_000 // len(part))
    start = time.monotonic()
    _ended(text)
    assert time.monotonic() - start < slack(2.0)
