# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A GNU notice that is one half of a choice of licences
(``gplheaders.HeaderGrant.shared``, roadmap item 88): no half answers, "or
later" or not; an "or" further on, or before no licence, is no choice."""
# pylint: disable=missing-function-docstring

import time

import pytest
from conftest import GivenWarnings
from matcher_db import GPL2_ROWS, Lic, seeded_db
from timing import slack

from licenseid.detector import LicenseDetector
from licenseid.gplheaders import declares_a_choice, header_grants

GPL = "GNU General Public License"
LGPL = "GNU Lesser General Public License"


def _granted(text: str) -> list[tuple[str, bool]]:
    return [(g.license_id, g.granted) for g in header_grants(text)]


@pytest.mark.parametrize(
    ("text", "shared"),
    [
        (f"Licensed under the {GPL} version 3 or later, or the MIT License.", True),
        (f"Licensed under the {GPL} v3.0 or later, or commercial terms.", True),
        (f"Licensed under the {LGPL} version 2.1 or the Mozilla Public License.", True),
        # The "or" of a grant joins nothing.
        (
            (
                f"Licensed under the {GPL}; either version 3 of the License, or (at "
                "your option) any later version."
            ),
            False,
        ),
        (f"Licensed under the {GPL} v3.0 or later.", False),
        (f"Licensed under the {GPL} version 3. Or ask us for MIT terms.", False),
        # An exception is no choice; a new line with a capital ends a header
        # with no full stop, one with "Or" does not.
        (f"Licensed under the {GPL} version 3, with the Classpath exception.", False),
        (f"Licensed under the {GPL} version 3\n * Contributions welcome, but", False),
        (f"Licensed under the {GPL} version 3\n * Or the MIT License.", True),
    ],
    ids=[
        "or-later-or-mit",
        "commercial",
        "lgpl-or-mpl",
        "notice",
        "v3",
        "next",
        "exception",
        "new-line",
        "new-line-or",
    ],
)
def test_a_grant_shared_with_more_terms_is_one_half(text: str, shared: bool) -> None:
    # Roadmap item 88: "or later" or not, the sentence grants a choice.
    assert [g.shared for g in header_grants(text)] == [shared]


def test_an_exception_doubts_and_a_new_line_ends_the_grant() -> None:
    # Roadmap item 88: "with" is no choice, but no sure ID either; a header
    # with no full stop ends at a new line that starts with a capital.
    notice = f"Licensed under the {GPL} version 3"
    assert _granted(f"{notice}, with the Classpath exception.") == [
        ("GPL-3.0-only", False)
    ]
    assert _granted(f"{notice}\n * Contributions welcome, but sign off.") == [
        ("GPL-3.0-only", True)
    ]
    assert _granted(f"{notice}\n * or the MIT License.") == [("GPL-3.0-only", False)]


def test_the_gpl_appendix_sample_notice_grants_nothing() -> None:
    # Its "or later" phrase is read off as the sample's, not the input's:
    # the "-only" reading left is no grant either.
    text = (
        "How to Apply These Terms to Your New Programs\n\n<one line to give "
        "the program's name and a brief idea of what it does.>\nCopyright (C) "
        "<year> <name of author>\n\nThis program is free software: you can "
        f"redistribute it and/or modify it under the terms of the {GPL} as "
        "published by the Free Software Foundation, either version 3 of the "
        "License, or (at your option) any later version."
    )
    assert _granted(text) == [("GPL-3.0-only", False)]


P = (
    "This program is free software; you can redistribute it and/or modify it "
    f"under the terms of the {GPL} as published by the Free Software "
    "Foundation; "
)


@pytest.mark.parametrize(
    ("text", "shared"),
    [
        # A choice right after the grant, past a dash, "at your option",
        # "under the terms of the".
        (f"{P}version 2 - or the MIT License.", True),
        (f"{P}version 2 and/or the Apache License 2.0.", True),
        (f"{P}version 2, alternatively under the Apache License 2.0.", True),
        (f"{P}version 2; or, at your option, the MIT License.", True),
        (f"{P}version 2 or version 3.", True),
        (f"{P}version 2 or 3.", True),
        (f"{P}version 2 or v3.", True),
        (f"{P}version 2 or a commercial license.", True),
        (f"{P}version 2 or proprietary terms.", True),
        (f"{P}version 2, or, if you prefer, the MIT License.", True),
        (f"{P}version 2, or alternatively the MIT License.", True),
        (f"{P}version 2 or else the MIT License.", True),
        (f"{P}version 2 or optionally the MIT License.", True),
        (f"{P}version 2 or Apache-2.0.", True),
        (f"{P}version 2 or MPL.", True),
        (f"{P}version 2 or the Artistic License.", True),
        (
            (
                f"{P}version 2 of the License, or (at your option) any later version, "
                "or the MIT License."
            ),
            True,
        ),
        (
            (
                "This library is free software; you can redistribute it and/or modify "
                f"it under the terms of either the {LGPL} version 2.1 or the Mozilla "
                "Public License version 1.1."
            ),
            True,
        ),
        # A name that runs on to the next line of a comment (cairo).
        (
            (
                " * This library is free software; you can redistribute it and/or\n"
                " * modify it under the terms of the GNU Lesser General Public\n"
                ' * License version 2.1 (the "LGPL") or, at your option, under the\n'
                " * terms of the Mozilla\n * Public License Version 1.1."
            ),
            True,
        ),
        # An "or" that joins something else, or no licence after it.
        (f"{P}version 2 or greater.", False),
        (f"{P}version 2 (see COPYING or LICENSE for details).", False),
        (
            (
                f"{P}version 2 of the License, or (at your option) any later version; "
                "see the file COPYING or http://www.gnu.org/licenses/."
            ),
            False,
        ),
        (f"{P}version 2 or later, but WITHOUT ANY WARRANTY.", False),
        (f"{P}version 2, which you can find at https://gnu.org or in COPYING.", False),
        (f"{P}version 2 or LICENSE file.", False),
        (f"{P}version 2 or COPYING.", False),
        (f"{P}version 2 or GitHub.", False),
        (f"{P}version 2 or Foo Inc.", False),
    ],
    ids=[
        "dash",
        "and-or",
        "alternatively",
        "option",
        "version",
        "number",
        "v-number",
        "commercial",
        "proprietary",
        "prefer",
        "or-alternatively",
        "else",
        "optionally",
        "id",
        "acronym",
        "named",
        "or-later-then-choice",
        "either",
        "next-line",
        "greater",
        "see",
        "or-later-see",
        "warranty",
        "find",
        "file",
        "copying",
        "capital",
        "company",
    ],
)
def test_a_choice_touches_the_grant(text: str, shared: bool) -> None:
    # Roadmap item 88's review: an "or" further on is no choice.
    assert [g.shared for g in header_grants(text)][:1] == [shared]


OL = f"{P}either version 2 of the License, or (at your option) any later version"


@pytest.mark.parametrize(
    ("tail", "shared"),
    [
        (", or the mit license.", True),
        (", or the three-clause BSD license.", True),
        (", or the new BSD license.", True),
        (", or Apache 2.0.", True),
        (", or the Apache 2.0 License.", True),
        (', or the "MIT License".', True),
        (", or the Lesser GPL.", True),
        (", or CeCILL-2.1.", True),
        (", or GPLv3.", True),
        (", or LGPLv2.1.", True),
        (", or MPL2.", True),
        (", or Apache2.", True),
        (', or "MIT".', True),
        (", or Expat.", True),
        (", or zlib.", True),
        (", or, at your choice, the MIT License.", True),
        (", or, at your discretion, the MIT License.", True),
        (", or, if you wish, the MIT License.", True),
        (", or a separate commercial licence.", True),
        (", or any commercial license.", True),
        (" (or the MIT License).", True),
        (" -- or the MIT License.", True),
        # An acronym or a licence noun that names no other licence.
        (", or US law.", False),
        (", or FSF.", False),
        ("\n * OR CONTACT us\n", False),
        (", or see the license file.", False),
        (", or view license terms in COPYING.", False),
        (", or read license terms in COPYING.", False),
        (", or your license key.", False),
        (", or copies of a license.", False),
        (", or a copy of the license.", False),
        (", or distribute copies of the license.", False),
        (", or 'license' files.", False),
        (", or Python 3 compatible code.", False),
        (", or Linux 2.6 kernels.", False),
        (", or MITx courses.", False),
        (", or BSDish systems.", False),
        (", or the License text.", False),
    ],
)
def test_more_wordings_of_a_choice(tail: str, shared: bool) -> None:
    # Roadmap item 88's third review: the "or later" form and the "-only" one.
    assert [g.shared for g in header_grants(OL + tail)][:1] == [shared]
    only = f"{P}version 2{tail}"
    assert [g.shared for g in header_grants(only)][:1] == [shared]


def test_version_only_runs_read_in_linear_time() -> None:
    text = f"Licensed under the {GPL} version 2" + " version only" * 70 + " x"
    start = time.monotonic()
    header_grants(text)
    assert time.monotonic() - start < slack(0.05)


@pytest.mark.parametrize(
    ("text", "answer"),
    [
        (f"Licensed under the {GPL} v2.0 only, or a commercial license.", []),
        (f"Licensed under the {GPL} v2.0 or later, or the MIT License.", []),
        (f"{GPL} v2.0 only, or a commercial license.", []),
        (f"License: {GPL} v2.0 or later or the MIT License", []),
        (f"Licensed under the {GPL} v2.0 only.", ["GPL-2.0-only"]),
        (f"{GPL} v2.0 only (see COPYING or LICENSE)", ["GPL-2.0-only"]),
        ("Licensed under the MIT License.", ["MIT"]),
    ],
)
def test_a_short_input_of_a_choice_answers_nothing(
    text: str, answer: list[str], given: GivenWarnings
) -> None:
    # Roadmap item 91: a name the name tier holds whole (under 30 words) is
    # one half of the choice the grant shares, as in the text tier.
    rows = [*GPL2_ROWS, Lic("MIT", "MIT License")]
    for path in seeded_db("test_grant_choice", rows):
        found = LicenseDetector(path).detect(text=text)
        assert [r["expression"] for r in found][:1] == answer
    given.take()


@pytest.mark.parametrize(
    ("text", "choice"),
    [
        (f"{GPL} v2.0 only, or a commercial license", True),
        (f"{GPL} version 3 or later, or the MIT License", True),
        (f"Licensed under the {GPL} version 3, or the MIT License.", True),
        (f"{GPL} v2.0 only", False),
        (f"{GPL} v2.0 or later; see COPYING or LICENSE", False),
        (f"{GPL} v2.0 only, see the website or the MIT License page", False),
        (f"{GPL} v3.0 or later (GPLv3+), or a commercial license", True),
        (f"{GPL} v3.0 only (GPL-3.0-only) or a commercial license", True),
        (f"{GPL} v3.0 only or LicenseRef-Commercial", True),
        (f"{GPL} v3.0 or later (GPLv3+)", False),
        # The "or later" phrase starts at the digit: "v3" is still a version.
        (f"{GPL} v3 or later (GPLv3+), or a commercial license", True),
        (f"{GPL} v2 or later, or proprietary", True),
        (f"{GPL} v3 or later (GPLv3+)", False),
        (f"{GPL} v3 or later.", False),
        (f"{GPL} v2 (GPLv2) or see COPYING", False),
        (f"{GPL}. Version 2 or the MIT License", False),
        (f"{GPL} and the MIT License, version 2 or 3", False),
    ],
)
def test_a_declared_value_needs_no_grant_lead(text: str, choice: bool) -> None:
    # Roadmap item 91: a value read whole is a declaration.
    assert declares_a_choice(text) is choice
