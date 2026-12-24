# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A choice whose licences are only named ("dual-licensed under the MIT
license and the Apache License, Version 2.0"): ``detect()`` answers both,
no text held (roadmap item 91). Names of works are made up, but for the
shapes of real headers (dulwich, memchr, oracledb)."""
# pylint: disable=missing-function-docstring

import pytest
from template_texts import long_text, template_texts_db

from licenseid.detector import LicenseDetector

IDS = (
    "Apache-2.0",
    "BSD-2-Clause",
    "BSD-3-Clause",
    "EPL-2.0",
    "GPL-2.0-only",
    "GPL-2.0-or-later",
    "ISC",
    "MIT",
    "UPL-1.0",
)

BOTH = "the MIT license and the Apache License, Version 2.0"
PAIR = "Apache-2.0 OR MIT"

#: dulwich's header, its "as public by" as written, the name a variable.
HEADER = """\
{title}# Copyright (C) 2013 Jane Roe <jane@example.org>
#
# {name} is dual-licensed under the Apache License, Version 2.0 and the GNU
# General Public License as {word} by the Free Software Foundation; version 2.0
# or (at your option) any later version. You can redistribute it and/or
# modify it under the terms of either of these two licenses.
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
# You should have received a copy of the licenses; if not, see
# <http://www.gnu.org/licenses/> for a copy of the GNU General Public License
# and <http://www.apache.org/licenses/LICENSE-2.0> for a copy of the Apache
# License, Version 2.0.
#
"""


@pytest.fixture(name="detector", scope="module")
def _detector(tmp_path_factory: pytest.TempPathFactory) -> LicenseDetector:
    return LicenseDetector(str(template_texts_db(tmp_path_factory.mktemp("c"), IDS)))


def _answer(detector: LicenseDetector, text: str) -> str:
    """The answer at the CLI's default threshold, or an empty string."""
    found = detector.detect(text=text)
    return found[0]["expression"] or "" if found and found[0]["score"] >= 0.85 else ""


@pytest.mark.parametrize("word", ["public", "published"])
@pytest.mark.parametrize("name", ["Dulwich", "Foobar", "JSZip", "This software"])
@pytest.mark.parametrize(
    "title",
    ["", "# repo.py -- For dealing with repositories.\n", "# repo.py\n", "#\n"],
)
def test_a_header_with_two_licences_named(
    detector: LicenseDetector, title: str, name: str, word: str
) -> None:
    text = HEADER.format(title=title, name=name, word=word)
    (result,) = detector.detect(text=text)
    assert result["expression"] == "Apache-2.0 OR GPL-2.0-or-later"
    assert not result["exact"]


def test_a_title_that_starts_with_the_name(detector: LicenseDetector) -> None:
    title = "# foobar - Simple command-line interface to Foobar\n"
    header = HEADER.format(title=title, name="{name}", word="public")
    assert _answer(detector, header.format(name="Foobar"))
    # Another work's name in the title: the subject may be a part of it.
    assert " OR " not in _answer(detector, header.format(name="Barfoo"))


@pytest.mark.parametrize(
    "text",
    [
        # An input under the 30 words of the name tier, and one over it.
        f"This project is dual-licensed under {BOTH}.",
        f"# foobar\n\nThis project is dual-licensed under {BOTH}." + "\n" * 3,
        "Licensed under either of Apache License, Version 2.0 or MIT license.",
        "Dual licensed under MIT and Apache 2",
        "Dual licensed under the Apache 2.0 and MIT licenses.",
        "This package is dual-licensed under MIT or Apache-2.0.",
        # A sentence that only repeats the choice.
        f"JSZip is dual-licensed under {BOTH}. You may choose either license.",
        (
            f"This project is dual-licensed under {BOTH}. You may use this code "
            "under the terms of either license, at your option."
        ),
        # Oracle's words.
        (
            "This software is dual-licensed to you under the MIT License as shown "
            "at https://example.org/licenses/mit/ and Apache License, Version 2.0 "
            "as shown at http://www.apache.org/licenses/LICENSE-2.0. You may choose "
            "either license."
        ),
    ],
)
def test_two_named(detector: LicenseDetector, text: str) -> None:
    assert _answer(detector, text) == PAIR


@pytest.mark.parametrize(
    "text",
    [
        # A name of several licences, or of none: half a choice.
        "This software is dual-licensed under the MIT and BSD licenses.",
        "This software is dual-licensed under the MIT License and the EPL.",
        "JSZip is dual-licensed under the MIT License and a commercial license.",
        "Dual licensed under MIT and Foobar.",
        # Three licences.
        "This software is dual-licensed under the MIT, ISC and Apache-2.0 licenses.",
        # More than a list, or terms after it.
        f"This software is dual-licensed under {BOTH}, except the logo.",
        f"This software is dual-licensed under {BOTH}. Companies must use the MIT.",
        f"This software is dual-licensed under {BOTH}. You must comply with both.",
        "Dual licensed under the MIT License and the MIT License.",
        "Dual licensed under the Apache License 2.0 or later and the MIT License.",
        # A part of the work, or no name of one.
        f"The documentation is dual-licensed under {BOTH}.",
        f"Nothing is dual-licensed under {BOTH}.",
        f"Portions is dual-licensed under {BOTH}.",
        f"This package uses Foobar.\nFoobar is dual-licensed under {BOTH}.",
        f"This software was dual-licensed under {BOTH}.",
        f"This software is not dual-licensed under {BOTH}.",
    ],
)
def test_doubt_gives_no_choice(detector: LicenseDetector, text: str) -> None:
    assert not _answer(detector, text)
    assert not _answer(detector, "Copyright (c) 2020 Jane Roe\n\n" + text)


def test_two_named_beside_another_notice_give_none(detector: LicenseDetector) -> None:
    # The tiers would find the Apache notice: half of what is offered.
    text = HEADER.format(title="", name="This software", word="published")
    text = text.replace("GNU\n# General Public License", "BSD\n# license")
    assert not _answer(detector, text)


def test_one_named_and_one_held(detector: LicenseDetector) -> None:
    text = f"This software is dual-licensed under {BOTH}.\n\n{long_text('MIT')}"
    (result,) = detector.detect(text=text)
    assert result["expression"] == PAIR
    assert result["texts"] == ["MIT"]
    # A text held that the offer leaves out: none.
    assert not _answer(detector, text.replace(long_text("MIT"), long_text("ISC")))


def test_a_filter_that_takes_a_party_gives_none(detector: LicenseDetector) -> None:
    text = f"This project is dual-licensed under {BOTH}."
    assert not detector.detect(text=text, exclude=["MIT"])
    (result,) = detector.detect(text=text, exclude=["ISC"])
    assert result["expression"] == PAIR


@pytest.mark.parametrize("words", [27, 28, 29, 30, 31])
def test_on_both_sides_of_the_short_input_bound(
    detector: LicenseDetector, words: int
) -> None:
    text = f"This project is dual-licensed under {BOTH}.\n\n"
    text += " ".join(["filler"] * (words - len(text.split())))
    assert _answer(detector, text) == PAIR
