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
from template_texts import long_text, template_texts_db
from timing import slack

from licenseid.choicealias import names_one_licence
from licenseid.choicenotice import choice_statements
from licenseid.choiceoffer import names
from licenseid.detector import LicenseDetector

IDS = ("Apache-2.0", "BSD-3-Clause", "GPL-2.0-only", "ISC", "MIT")
PAIR = "Apache-2.0 OR MIT"
APACHE = "the Apache License, Version 2.0"
BOTH = f"the MIT license and {APACHE}"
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


@pytest.mark.parametrize(
    "text",
    [
        "This software is licensed under either of MIT or ISC.",
        "This software is dual licensed, licensed under the MIT or ISC licence.",
    ],
)
def test_a_sentence_of_two_phrases_is_one_statement(text: str) -> None:
    assert choice_statements(text) == [text]


@pytest.mark.parametrize(
    "verb", ["licensed", "available", "released", "distributed", "provided", "offered"]
)
def test_each_verb_of_a_plain_choice(verb: str) -> None:
    text = f"This software is {verb} under the MIT license or the ISC license."
    assert choice_statements(text) == [text]


@pytest.mark.parametrize(
    "text",
    [
        # Versions of one licence, or no second one.
        "Licensed under the GPL version 2 or any later version.",
        "Licensed under the GNU GPL version 2 or (at your option) any later version.",
        "Licensed under the GPL version 2 or any later version of the GPL.",
        "Licensed under the GPL v2 or later GNU versions.",
        "Licensed under GPLv2v3 or MIT.",
        "Licensed under the MIT license or similar terms.",
        "Licensed under the MIT license or the MITRE terms.",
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
    "text",
    [
        "Licensed under the MIT license and the BSD-3-Clause or new BSD license.",
        "Licensed under the MIT or MIT license and the ISC license.",
        "Licensed under the Apache License, Version 2.0 and the MIT license or MIT.",
        "Licensed under the MIT license, the BSD-3-Clause or new BSD license.",
        # An address may add a condition, or name another licence.
        "Licensed under the MIT license https://commonsclause.com/ or ISC.",
        "Licensed under the MIT license or ISC: www.commonsclause.com",
        # A licence is named before the older phrase.
        "Licensed under the MIT license or a choice of two licenses: ISC or MIT.",
        "Licensed under GPL-2.0-only or MIT, or under either of ISC or Apache-2.0.",
        "Licensed under the ISC license or a dual ISC/MIT license.",
    ],
)
def test_more_than_two_names_give_no_answer(
    detector: LicenseDetector, text: str
) -> None:
    """The "or" may join two names of one licence beside one also required."""
    assert _answer(detector, text) == ""


@pytest.mark.parametrize(
    "rest",
    [
        ", so that Apache or BSD code fits.",
        ", see LICENSE or the MIT website.",
        " and can be used in proprietary or GPL software.",
        ", a permissive license like the BSD or ISC licenses.",
        " on BSD or GNU systems.",
        " - no GPL or AGPL code is used.",
        ", not the GPL or LGPL.",
        " rather than the GPL or LGPL.",
        " instead of the GPL or LGPL.",
        " without GPL or LGPL code.",
        ", unlike the GPL or LGPL.",
        ", which fits GPL or Apache code.",
        ", but bundles GPL or LGPL tools.",
        ", found in COPYING or MIT-LICENSE.",
        " or similar to the BSD.",
        " or compatible Apache terms.",
        " or any GNU licence.",
        "\n\n## Parser\n\nIt takes GPL or LGPL code.",
        "\n#\n# GPL or LGPL code.",
        " \n\nGPL or LGPL code.",
        " \n#\n# GPL or LGPL code.",
        " or newer GNU terms.",
        " or the above GPL terms.",
        " (see LICENSE or the MIT website).",
    ],
)
def test_an_or_of_another_clause_states_no_choice(rest: str) -> None:
    """So the one licence named stays the answer."""
    text = "This software is available under the MIT license"
    assert choice_statements(f"{text}{rest}") == []
    assert choice_statements(f"{text} or the ISC license.")


@pytest.mark.parametrize("end", [". ", ".\n", "; ", "! "])
@pytest.mark.parametrize("name", ["MIT", "ISC", "GPL", "Apache-2.0"])
def test_a_choice_of_a_part_in_the_next_sentence(
    detector: LicenseDetector, name: str, end: str
) -> None:
    """The phrase of the first sentence does not reach the "or" of the next."""
    text = f"This software is licensed under {name}{end}The parser is available "
    assert _answer(detector, f"{text}under MIT or ISC.") in {"", name}


@pytest.mark.parametrize(
    "terms",
    [
        "You may not use this software except in compliance with {} terms.",
        (
            "This file may not be copied, modified or distributed except according "
            "to {} terms."
        ),
    ],
    ids=["use", "copy"],
)
def test_these_terms_may_be_the_next_ones(
    detector: LicenseDetector, terms: str
) -> None:
    text = f"This software is dual-licensed under {BOTH}. {terms}\n\n1. Study only."
    assert _answer(detector, text.format("those")) == PAIR
    assert _answer(detector, text.format("these")) == ""


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Licensed under MIT or GPLv2.", "GPL-2.0-only OR MIT"),
        ("Licensed under the GPLv2 or MIT license.", "GPL-2.0-only OR MIT"),
        # Its version stands in the address alone.
        (
            "Dual licensed under GPL https://gnu.org/licenses/gpl-2.0.html and MIT.",
            "GPL-2.0-only OR MIT",
        ),
        (
            "This software is available under a choice of two licenses: MIT or ISC.",
            "ISC OR MIT",
        ),
    ],
    ids=["glued", "glued-first", "gnu-address", "older-phrase"],
)
@pytest.mark.usefixtures("given")
def test_a_choice_with_a_gnu_name_or_an_older_phrase(
    detector: LicenseDetector, text: str, expected: str
) -> None:
    assert _answer(detector, text) == expected


@pytest.mark.parametrize(
    "name",
    [
        "Apache License, Version 2.0",
        "Apache License 2.0",
        "Apache-2.0",
        "Apache 2.0 license",
    ],
)
@pytest.mark.parametrize("written", ["{n} {a}", "{n}: {a}", "{n} <{a}>"])
def test_the_page_of_a_licence_is_no_part_of_it(name: str, written: str) -> None:
    first = written.format(n=name, a=AT)
    second = written.format(n="the MIT license", a=MIT_AT)
    assert names(f" {first}, or {second}") == names(f" {name}, or the MIT license")


@pytest.mark.parametrize(
    "address",
    [
        "https://spdx.org/licenses/MIT-0.html",
        "https://opensource.org/licenses/MIT-0",
        "https://opensource.org/licenses/ISC",
        AT,
        f"{MIT_AT}?and=more",
    ],
)
def test_the_page_of_another_licence_stays(address: str) -> None:
    assert names(f" MIT {address} or Zlib") != ["MIT", "Zlib"]
    assert names(f" Apache-2.0 {AT}?x or Zlib") != ["Apache-2.0", "Zlib"]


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


@pytest.mark.parametrize(
    ("after", "expected"),
    [
        ("Commons Clause applies.", ""),
        ("The Commons-Clause applies.", ""),
        ("The Common\u2019s\nClause applies.", ""),
        ("See https://commonsclause.com/.", ""),
        ("The images have a Creative Commons clause.", "ISC OR MIT"),
        ("It is common. Clauses are kept.", "ISC OR MIT"),
    ],
)
def test_a_clause_added_to_both(
    detector: LicenseDetector, after: str, expected: str
) -> None:
    """Commons Clause, wherever named, takes rights away from both."""
    text = "This software is available under the MIT license or the ISC license."
    assert _answer(detector, f"{text}\n\n{after}") == expected


NAMES_OF_ONE = {
    "This project is licensed under the terms of the Modified BSD License (also"
    " known as New or Revised or 3-Clause BSD), as follows:": "BSD-3-Clause",
    'Released under the BSD 3-Clause ("New" or "Revised" BSD) License.': "BSD-3-Clause",
    "Licensed under the New BSD or Modified BSD license:": "BSD-3-Clause",
    'Available under the 3-clause BSD license (the "New BSD" or "Modified BSD"'
    " license).": "BSD-3-Clause",
    "Licensed under the MIT license (also called Expat or X11 MIT).": "MIT",
    "Licensed under the Apache License, Version 2.0 (Apache-2.0 or ALv2 or Apache"
    " 2).": "Apache-2.0",
}


@pytest.mark.parametrize("line", NAMES_OF_ONE)
def test_names_of_one_licence_above_its_text_are_no_choice(
    detector: LicenseDetector, line: str
) -> None:
    """The candidate of 0.11.3 gave no answer for the whole file."""
    expected = NAMES_OF_ONE[line]
    assert choice_statements(line) == []
    assert _answer(detector, f"{line}\n\n{long_text(expected)}") == expected


@pytest.mark.parametrize(
    "words",
    [
        "New BSD or Modified BSD license",
        "BSD license or the BSD 3-Clause license",
        "Simplified BSD License (also known as FreeBSD or 2-Clause BSD)",
        "three-clause BSD or the New BSD",
        "BSD License 2.0 or BSD-3-Clause",
        "Berkeley Software Distribution (BSD) 3-Clause or BSD New",
        "BSD 1-Clause or one-clause BSD license",
        "New BSD or Modified BSD license (c) 2012 Foo Inc.",
        "[New BSD](docs/LICENSE2.md) or [BSD-3-Clause](https://example.org/2)",
        "0BSD or BSD Zero Clause License",
        "0BSD license (BSD Zero Clause or 0-clause BSD)",
        'MIT License or "Expat" MIT license, 2020',
        "MIT license [1] (also MIT/X11 or Expat MIT)",
        "MPL 2.0 or the Mozilla Public License, version 2",
        "Mozilla Public License 1.1 (MPL-1.1 or MPL 1.1, GPL-incompatible)",
        "GNU Lesser or Library GPL version 2.1",
        'GNU "Library" or "Lesser" GPL',
        "GNU LGPL 2.1 or LGPLv2.1",
        "GNU Lesser General Public License v2.1 (LGPL-2.1 or Lesser GPL)",
        "GNU Affero General Public License v3 (AGPLv3 or Affero GPL)",
        "GPLv2 or GPL-2.0",
        "GPLv2 or GNU GPL 2, June 1991",
        "GNU General Public License (GPL or GNU GPL), version 2",
        "Apache License, Version 2.0, January 2004 (Apache-2.0 or ALv2 or Apache)",
        "Apache License (http://example.org/1 or Apache 2.0)",
        "Boost Software License 1.0 or BSL-1.0",
        "zlib or zlib/libpng license",
        "zlib or Zlib license of Foo Inc",
        "zlib or Zlib, by Foo Inc",
        "MIT license (LICENSE-MIT or http://example.org/licenses/MIT)",
        "MIT license (LICENSE-MIT or http://example.org/licenses/MIT), by Foo Inc",
        "New BSD or Modified BSD license, by Foo 4 Inc",
        "MIT or Expat MIT license (LICENSE file or http://example.org/1), by Foo",
        "3-Clause BSD License (commonly referred to as New BSD or Modified BSD)",
        "GPLv3 or the GNU GPL as published by the Free Software Foundation",
        "GPLv3 or GNU GPL v3.0, 29 June 2007",
        "GPLv3+ or GPL-3.0-or-later",
        "ISC license (Internet Software Consortium or ISC)",
        "ISC license, functionally equivalent to the MIT or 2-clause BSD license",
        "ISC license, similar to the MIT or BSD",
    ],
)
def test_two_names_of_one_licence(words: str) -> None:
    """Years, addresses and what the licence is like are no name."""
    assert names_one_licence(f" the {words}")


@pytest.mark.parametrize(
    "words",
    [
        "BSD 2-Clause or the BSD 3-Clause license",
        "New BSD or Simplified BSD license",
        "original BSD or the revised BSD",
        "BSD license (3-clause) or BSD (four clause)",
        "BSD-2-Clause or BSD-2-Clause-Patent",
        "BSD 3-Clause license or the BSD 3-Clause Clear license",
        "BSD 3-Clause or the BSD Zero Clause License",
        "Modified BSD or BSD with advertising clause",
        "Modified BSD or BSD License with advertising",
        "MIT or MIT-0 license",
        "MIT license or the MIT No Attribution license",
        "GPLv2 or GPLv3",
        "GPL version 2 or the GPL, version 3",
        "GPL-2.0-only or GPL-2.0-or-later",
        "GPLv2 or GPLv2 with Classpath exception",
        "MPL 1.1 or MPL 2.0",
        "Eclipse Public License 1.0 or the Eclipse Distribution License 1.0",
        "Artistic License 1.0 or the Clarified Artistic License",
        "GNU Lesser GPL or the GNU GPL version 3",
        "GPLv3 or the GNU Affero GPL v3",
        "LGPL version 3 or the GNU General Public License version 3",
        "AGPL version 3 or the GNU General Public License version 3",
        "GPL version 2 or the GNU Free Documentation License",
        "LGPL or the GPL",
        "MIT license or the BSD license",
        "MIT license or the GNU license",
        "Apache License 2.0 or the Apache License 1.1",
        "MIT license (similar to the Expat) or Apache 2.0",
        "MPL 2.0 or the GNU General Public License, version 2.0",
        "MIT license or the GNU General Public License",
        "Artistic License or the GNU General Public License",
        "BSD or 0BSD",
        "MIT license or the equivalent ISC license",
        "GPLv3 or the simpler MIT license",
        "MIT License or the MIT License (No Attribution)",
        "New BSD License or the BSD License, 2-clause",
        "BSD License - 3 clause or BSD License - 2 clause",
        "BSD 2-Clause License or the BSD 2-Clause License plus Patent",
        "GPLv2 or GPLv2 (Classpath exception)",
        "GPL v2 or GPL license, version three",
        "GNU GPL version 2 or the GNU GPL, either version 3",
        "GPL-2.0-only or GPL-2.0+",
        "GNU Library GPL or the GNU Lesser GPL, version 2.1",
        "MIT License (MIT or Expat MIT) or the CDDL",
        "New BSD or Modified BSD license, or under the CDDL",
        "terms of its own",
    ],
)
def test_two_licences_are_a_choice(words: str) -> None:
    """Each was read as one licence, or might be: half of the choice."""
    assert names_one_licence(f" the {words}") is False


def test_a_sentence_that_says_dual_is_a_choice_by_any_names() -> None:
    text = "Dual licensed under the New BSD or Modified BSD license."
    assert choice_statements(text) == [text]


def test_a_licence_of_the_next_sentence_makes_no_choice() -> None:
    text = "Licensed under the New BSD or Modified BSD license. Or take the MIT."
    assert choice_statements(text) == []


@pytest.mark.parametrize(
    ("name", "held", "expected"),
    [
        ("MIT license", "MIT", "GPL-2.0-only OR MIT"),
        ("Apache License 2.0", "Apache-2.0", "Apache-2.0 OR GPL-2.0-only"),
    ],
)
@pytest.mark.usefixtures("given")  # the form of "version 2" is a guess
def test_a_choice_of_a_gnu_licence_in_full_gives_both(
    detector: LicenseDetector, name: str, held: str, expected: str
) -> None:
    """The first form of the rule did not know "GNU": half of the choice."""
    line = (
        f"This software is available under the {name} or the GNU General Public"
        " License version 2."
    )
    assert _answer(detector, f"{line}\n\n{long_text(held)}") == expected
