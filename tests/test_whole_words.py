# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A pattern that looks for a word anywhere in a text matches the whole word,
never a piece of another ("version" in "Conversion", "or" in "for")."""
# pylint: disable=missing-function-docstring,protected-access

import re

import pytest

from licenseid import choicematch, classify, mentions
from licenseid.markers import MarkerDetector


@pytest.mark.parametrize(
    ("pattern", "text", "left"),
    [
        (
            mentions._RE_VERSION_WORD,
            "Apache License, Version 2.0",
            "Apache License 2.0",
        ),
        (mentions._RE_VERSION_WORD, "Apache License version 2.0", "Apache License 2.0"),
        (mentions._RE_VERSION_WORD, "Foo Conversion 2.0", "Foo Conversion 2.0"),
        (mentions._RE_VERSION_WORD, "Subversion License", "Subversion License"),
        (choicematch._RE_ARTICLE, "The MIT license", " MIT license"),
        (choicematch._RE_ARTICLE, "Breathe MIT license", "Breathe MIT license"),
    ],
)
def test_a_word_inside_another_is_left_alone(
    pattern: re.Pattern[str], text: str, left: str
) -> None:
    assert pattern.sub(" ", text) == left


@pytest.mark.parametrize(
    ("name", "license_id"),
    [
        ("GPL 2.0 or later", "GPL-2.0-or-later"),
        ("GPL v2 or any later version", "GPL-2.0-or-later"),
        ("GPL v2or later", "GPL-2.0-or-later"),
        ("GPL v2 for later use", "GPL-2.0-only"),
        ("GPL v2 vendor newer", "GPL-2.0-only"),
    ],
)
def test_only_the_word_or_grants_later_versions(name: str, license_id: str) -> None:
    assert mentions._name_variants(name)[-1] == license_id


@pytest.mark.parametrize(
    ("words", "mention"),
    [("Licensed", True), ("Relicensed", True), ("Unlicensed", False)],
)
def test_unlicensed_is_no_grant(words: str, mention: bool) -> None:
    text = f"{words} under the MIT License"
    assert bool(mentions._RE_LICENSE_MENTION.search(text)) is mention


@pytest.mark.parametrize(
    ("heading", "section"),
    [
        ("## Setup", True),
        ("## Examples", True),
        ("## Building from source", True),
        ("## Supported versions", True),
        ("## Acknowledgements", True),
        ("## Deployment", True),
        ("## Deployments", True),
        ("# Setup\u8aac\u660e", True),
        ("# Build2", True),
        ("# Usage_notes", True),
        ("# Setup\u0131", True),
        ("## Getting started", True),
        ("# Setupware License", False),
        ("# Buildroot", False),
        ("# FAQbot License", False),
        ("# Exampleton", False),
        ("# Supporters of Maps License", False),
    ],
)
def test_a_section_heading_is_a_whole_word(heading: str, section: bool) -> None:
    assert bool(classify._RE_NON_LICENSE_SECTION.match(heading)) is section


@pytest.mark.parametrize(
    ("line", "value"),
    [
        ("License: MIT", "MIT"),
        ("Project-License: MIT", "MIT"),
        ("$QT_BEGIN_LICENSE:BSD$", "BSD"),
        (r"maps for walkers\nLicense: MIT", "MIT"),
        (r"maps for walkers\tLicense: MIT", "MIT"),
        ("Sublicense: GPL-3.0-only", None),
        ("NoLicense: GPL-3.0-only", None),
        ("isAnnualLicense = MIT", None),
    ],
)
def test_a_licence_field_has_a_key_of_its_own(line: str, value: str | None) -> None:
    found = MarkerDetector._RE_LICENSE_FIELD.search(line)
    assert (found[1] if found else None) == value
