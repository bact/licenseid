# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A choice of licences that the input also ends is no answer
(``licenseid.choiceended``, roadmap item 91): "This project is dual-licensed
under MIT and Apache-2.0. ... As of version 2.0, it is under the GPL"."""
# pylint: disable=missing-function-docstring,redefined-outer-name

import json
import time
from pathlib import Path

import pytest
from several_texts import LONG_TEXTS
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
IDS = {"mit", "isc", "apache-2.0", "gpl-3.0-only", "ruby", "zlib", "openssl"}

ENDED = [
    "As of version 2.0, foo is licensed under the GPL-3.0-only.",
    "Starting with 2.0, the project is available under the ISC License.",
    "Since v2 the code is released under the ISC License.",
    "From 1 January 2024 foo is licensed under the ISC License.",
    "Foo is licensed under the ISC License as of version 3.",
    "Version 2.0 and later are licensed under the GPL-3.0-only.",
    "Versions from 2.0 are licensed under the ISC License.",
    "Newer versions are licensed under the ISC License.",
    "### Since version 2\n\nLicensed under the ISC License.",
    "## From version 2.\n\nLicensed under the ISC License.",
    "Foo is now licensed under the ISC License.",
    "Foo is now only available under the ISC License.",
    "Foo is now distributed under the GPL.",
    "The project was relicensed under the ISC License in 2023.",
    "The project has been relicensed from MIT/Apache-2.0 to the GPL-3.0-only.",
    "- Relicensed under the ISC License.\n- Faster.",
    "- Faster\n- Relicensed under the ISC License",
    "We changed the license to ISC in 2.0.",
    "This software is no longer dual-licensed.",
    "This choice is no longer offered.",
    "It is no longer licensed under the MIT License.",
    "It is no longer available under MIT.",
    "Update: we no longer use the Apache License.",
    "This no longer applies since version 2.0.",
    "The Apache License is no longer offered.",
    "This project is licensed under the ISC license.",
    "This project is licensed under the GPL-3.0-only.",
    "This project is licensed under the GNU General Public License version 3.",
    # A licence the List does not hold, or not by this name.
    "As of version 2.0, foo is licensed under the Business Source License 1.1.",
    "As of version 2.0, foo is licensed under the Server Side Public License.",
    "As of version 2.0, foo is licensed under a commercial license.",
    "This project is now licensed under the Elastic License 2.0.",
    "This project is licensed under a proprietary software license.",
    # Relicensed, with a time or "since" in between.
    "We have since relicensed to GPL-3.0-only.",
    "Foo has since been relicensed under the GPL-3.0-only.",
    "In 2020 the project was relicensed under the GPL-3.0-only.",
    "In March 2020, we relicensed to the GPL-3.0-only.",
    "We no longer offer the MIT license.",
    # A licence of the choice for each part.
    "- MIT for the library\n- Apache-2.0 for the server",
    "* MIT license for the client code\n* Apache License 2.0 for everything else",
    "- The library is under MIT\n- The server is licensed under Apache-2.0",
    "- Library: MIT\n- Server: Apache-2.0",
    "The library is MIT and the server is Apache-2.0.",
]
STANDS = [
    # Of a part, or of the versions before.
    "The bundled font is licensed under the ISC license.",
    "The bundled font has been relicensed under the ISC license.",
    "The vendored parser is now licensed under the ISC License.",
    "The bundled font is no longer licensed under the MIT License.",
    "Documentation is now licensed under the ISC License.",
    "As of version 2.0, the documentation is licensed under the ISC License.",
    "Contributions are licensed under the MIT license.",
    "Contributions are now licensed under the ISC License.",
    "Versions before 2.0 are licensed under the ISC License.",
    "Before 2.0 it was released under the ISC License.",
    # Of another licence, or of the choice itself.
    "Foo is no longer licensed under the GPL.",
    "The old GPL license no longer applies.",
    "Foo was relicensed from the GPL-3.0-only in 2019.",
    "We changed the license from GPL to MIT/Apache in version 0.4.",
    "- Relicensed under MIT/Apache-2.0",
    "Since version 0.5 the project is licensed under MIT OR Apache-2.0.",
    "As of version 1.0, foo is available under either license.",
    "As of version 1.0, foo is licensed under these terms.",
    "Foo is now licensed under both.",
    "Foo is no longer licensed under the LGPL.",
    "Foo is no longer licensed under the MIT License only.",
    "Foo is no longer licensed only under Apache-2.0.",
    "Foo is no longer licensed under the MIT License alone.",
    "Foo is no longer licensed under just the MIT License.",
    "Foo is no longer licensed under the MIT License, but under MIT or Apache-2.0.",
    "Foo is now released under GPL-compatible licenses.",
    "This project is licensed under BSD-style terms.",
    "As of version 1.0, foo is licensed under two licenses instead of the GPL.",
    "- Foo no longer uses a dependency under the Apache License.",
    "- The link to the Apache license is no longer valid.",
    "- The bundled Apache license is no longer valid.",
    "- The vendored parser's MIT license no longer applies.",
    "Since version 1.0, foo is released under these licenses; it was ISC before.",
    "This project is licensed under the same terms as Rust, not the GPL.",
    "Foo is now released under these terms, moved from the GPL-3.0-only.",
    # A licence named far from the grant is not the one it grants.
    f"Foo is now licensed under these terms {'which are said ' * 6} ISC",
    'Licensed under the Apache License, Version 2.0 (the "License").',
    "This project is licensed under the terms of either license.",
    "This project is licensed under Apache-2.0 or MIT.",
    "This project is licensed under the terms in LICENSE.",
    "As of version 2.0, foo is licensed under the same License.",
    "The project is now released under the Expat License.",
    "This project is licensed under the same License as Rust itself.",
    "As of version 2.0, foo is licensed under the terms of the LICENSE file.",
    "As of version 2.0, foo is licensed under the Apache Software License.",
    "In 2020 the project was relicensed under MIT and Apache-2.0.",
    "We have since relicensed the docs under the ISC License.",
    "Contributions are licensed under the Business Source License.",
    # Lists of the choice itself, and one part alone.
    "- MIT\n- Apache-2.0",
    "- MIT for details\n- Apache-2.0 for more information",
    "- MIT: see LICENSE-MIT for details\n- Apache-2.0: see LICENSE-APACHE",
    "- LICENSE-MIT: MIT\n- LICENSE-APACHE: Apache-2.0",
    "- The library is MIT\n- The tests are MIT",
    "- The library is under MIT or Apache-2.0\n- The docs are under MIT",
    "The library is MIT and the examples are ISC.",
    "- MIT: https://spdx.org/licenses/MIT\n"
    + "- Apache-2.0: https://spdx.org/licenses/Apache-2.0",
    "Files of others:\n\n- The library: MIT\n- The server: Apache-2.0",
    "The default is MIT.",
    "- MIT for the code\n- Apache-2.0 for the code",
    "This project is licensed under terms that need no commercial license.",
    "Foo is now released under open terms rather than a proprietary license.",
    # Why there are two, and what each is called.
    "- MIT for simplicity\n- Apache-2.0 for patent protection",
    "Choose MIT for small projects and Apache-2.0 for large ones.",
    "- MIT for downstream users\n- Apache-2.0 for contributors",
    "- Option 1: MIT\n- Option 2: Apache-2.0",
    "One is MIT, the other is Apache-2.0.",
    "- Permissive: MIT\n- Patent grant: Apache-2.0",
    "Dependencies:\n- libfoo is licensed under MIT\n- libbar is under Apache-2.0",
    # Of neither.
    "Python 2 is no longer supported.",
    "- Python 2 is no longer supported\n- license: changed the badge",
    "Support for version 1 is no longer provided under any circumstances.",
    "This no longer applies to Windows.",
    "Older versions needed nightly Rust. This no longer applies.",
    "It is no longer available on PyPI.",
    "- It no longer applies patches on Windows.",
    "- Switched to OpenSSL 3",
    "- We switched to zlib for compression.",
    "- Changed to BSD sockets",
    "- Foo no longer uses Apache Commons.",
    "- The Apache Spark backend is no longer available.",
    "- The MIT mirror is no longer available.",
    "Foo is now available under GNU/Linux and Windows.",
    "Foo is now available under Ruby 3.",
    "You no longer need to accept the license when installing.",
    "The library no longer uses the MIT-licensed parser.",
    "Moved the license to its own file.",
    "The library is now available under the name foo2.",
    "As of version 2.0, foo needs Python 3.8.",
    "Foo now supports Windows.",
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
        assert not detector.detect(text=text)


@pytest.mark.parametrize("said", STANDS)
def test_a_choice_that_stands(detector: LicenseDetector, said: str) -> None:
    assert not _ended(f"{CHOICE}\n\n{said}")
    text = f"# Foo\n\n{PROSE}\n\n## License\n\n{CHOICE}\n\n{said}\n"
    assert detector.detect(text=text)[0]["expression"] == PAIR


def test_the_end_of_the_lesser_gpl_is_not_the_gpl_s() -> None:
    choice = "Dual-licensed under BSD-3-Clause and the GPL version 2."
    said = "Foo is no longer licensed under the GNU {}."
    for name, expected in (("Lesser GPL", False), ("GPL", True)):
        text = f"{choice}\n\n{said.format(name)}"
        assert ended(text, [choice], lambda word: False) is expected


def test_a_choice_of_texts_held_that_has_ended(detector: LicenseDetector) -> None:
    # No answer, never one text of the two.
    texts = "\n\n".join(long_text(name) for name in ("MIT", "ISC"))
    choice = "This project is dual-licensed under the MIT and ISC licenses."
    text = f"{choice}\n\n{{}}\n\n{texts}\n"
    found = detector.detect(text=text.format("Foo is no longer under the GPL."))
    assert found[0]["expression"] == "ISC OR MIT"
    assert not detector.detect(text=text.format(ENDED[0]))


@pytest.mark.parametrize(
    "path", sorted(LONG_TEXTS.glob("*.json")), ids=lambda p: p.stem
)
def test_no_licence_text_ends_a_choice(path: Path) -> None:
    # "You may no longer exercise any of the rights granted to You by this
    # License" (AFL-3.0, OSL-3.0).
    text = json.loads(path.read_text(encoding="utf-8"))["license_text"]
    assert not ended(f"{CHOICE}\n\n{text}", [CHOICE], lambda word: True)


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


@pytest.mark.parametrize(
    ("offer", "said", "expected"),
    [
        ("MIT and the GNU General Public License version 2", "GPLv2", False),
        ("MIT and the GNU General Public License version 2", "the LGPL", True),
        ("MIT and the LGPL version 2.1", "the GNU Lesser GPL", False),
        ("MIT and GPLv2", "the Affero GNU GPL", True),
        ("MIT and GPLv2+", "the GNU General Public License", False),
        ("MIT and LGPLv3", "the GNU Lesser General Public License", False),
        ("MIT and the Boost Software License 1.0", "BSL-1.0", False),
        ("MIT and the Boost Software License 1.0", "BSD-3-Clause", True),
        ("MIT and EPL-2.0", "the Eclipse Public License 2.0", False),
        ("MIT and MPL-2.0", "the Mozilla Public License 2.0", False),
        ("MIT and the Elastic License", "the Elastic License 2.0", False),
        ("MIT and the Elastic License", "the Business Source License", True),
    ],
)
def test_one_licence_by_two_names(offer: str, said: str, expected: bool) -> None:
    choice = f"This project is dual-licensed under {offer}."
    text = f"{choice}\n\nThis project is licensed under {said}."
    assert ended(text, [choice], lambda word: word.lower() in IDS) is expected


def test_a_long_sentence_is_no_heading() -> None:
    long = "Since version 2 " + "a very long line " * 4 + "goes here"
    assert not _ended(f"{CHOICE}\n\n{long}\n\nLicensed under the ISC License.")


@pytest.mark.parametrize(
    "part",
    [
        "no longer ",
        "licensed under ",
        "as of 1 ",
        "since version 2 ",
        "a. ",
        "\n\n",
        "a.",
        ".",
        "_",
        "7f3a",
        "1",
    ],
)
def test_the_time_is_linear(part: str) -> None:
    text = CHOICE + "\n\n" + part * (60_000 // len(part))
    start = time.monotonic()
    _ended(text)
    assert time.monotonic() - start < slack(2.0)
