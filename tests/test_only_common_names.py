# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""``only_common`` drops a licence a short text names, as it drops a text
(roadmap item 74)."""
# pylint: disable=missing-function-docstring,redefined-outer-name

from collections.abc import Generator
from typing import Any

import pytest
from conftest import GivenWarnings
from db_asserts import safe_home  # noqa: F401  # pylint: disable=unused-import
from matcher_db import Lic, seeded_db

from licenseid.detector import LicenseDetector
from licenseid.retrieval import name_filter
from licenseid.types import DetectOptions

SENTENCE = "This project is licensed under the {}."
ROWS = (
    Lic("MIT", "MIT License", is_osi_approved=True, search_text="permission granted"),
    Lic("Free-1.0", "Freedom Tool License", is_fsf_libre=True, search_text="tool"),
    Lic("Rare-1.0", "Seldom Seen License", search_text="seldom seen at all"),
    Lic(
        "Rare-1.1",
        "Seldom Seen License Revised",
        is_osi_approved=True,
        search_text="revised",
    ),
    Lic("Off-1.0", "Homemade License", is_spdx=False, search_text="homemade"),
    Lic("AGPL-1.0", "Affero Public", is_fsf_libre=True, is_deprecated=True),
    Lic("AGPL-1.0-only", "Affero Public only", search_text="affero only"),
    Lic("GPL-2.0-with-GCC-exception", "GCC", is_deprecated=True),
    Lic("LGPL-2.1", "GNU lesser", is_osi_approved=True, is_deprecated=True),
    Lic("GPL-2.0-only", "GNU two only", is_osi_approved=True, search_text="gnu two"),
)


@pytest.fixture(scope="module")
def detector() -> Generator[LicenseDetector, None, None]:
    for path in seeded_db("test_only_common_names", ROWS):
        yield LicenseDetector(path)


def answers(detector: LicenseDetector, **kwargs: Any) -> list[str]:
    return [r["expression"] for r in detector.detect(**kwargs)]


@pytest.mark.parametrize(
    ("name", "license_id", "common"),
    [
        ("MIT License", "MIT", True),
        ("Freedom Tool License", "Free-1.0", True),
        ("Seldom Seen License", "Rare-1.0", False),
    ],
)
def test_a_name_answers_only_a_common_licence(
    detector: LicenseDetector,
    given: GivenWarnings,
    name: str,
    license_id: str,
    common: bool,
) -> None:
    text = SENTENCE.format(name)
    assert answers(detector, text=text)[0] == license_id
    assert answers(detector, text=text, only_common=False)[0] == license_id
    # None, not the common licence whose name is near ("... License Revised").
    kept = answers(detector, text=text, only_common=True)
    assert kept[:1] == ([license_id] if common else [])
    assert ("too few words for text" in given.lines()) is not common


def test_only_spdx_holds_for_a_name_too(
    detector: LicenseDetector, given: GivenWarnings
) -> None:
    text = SENTENCE.format("Homemade License")
    assert answers(detector, text=text, only_spdx=False) == ["Off-1.0"]
    assert not given.lines()
    assert not answers(detector, text=text)
    assert "too few words for text" in given.lines()


def test_an_id_with_its_grant_is_not_dropped(detector: LicenseDetector) -> None:
    """Left open: item 74 of the roadmap."""
    text = "licensed under AGPL-1.0 or later"
    assert answers(detector, text=text, only_common=True) == ["AGPL-1.0-or-later"]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"text": "Rare-1.0"},
        {"text": "Seldom Seen License"},
        {"license_id": "Rare-1.0"},
        {"text": "SPDX-License-Identifier: Rare-1.0"},
        {"text": '{"license": "Rare-1.0"}'},
    ],
    ids=["id", "name", "license_id", "tag", "field"],
)
def test_a_declaration_is_never_dropped(
    detector: LicenseDetector, kwargs: dict[str, Any]
) -> None:
    assert answers(detector, only_common=True, **kwargs) == ["Rare-1.0"]


@pytest.mark.parametrize(
    ("license_id", "options", "dropped"),
    [
        ("Rare-1.0", {}, False),
        ("Rare-1.0", {"only_common": True}, True),
        ("MIT", {"only_common": True}, False),
        ("MIT", {"only_common": True, "exclude": ["mit"]}, True),
        ("MIT", {"exclude": ["mit"]}, True),
        ("Off-1.0", {}, True),  # only_spdx is on by default
        ("Off-1.0", {"only_spdx": False}, False),
        ("AGPL-1.0", {}, False),
        ("AGPL-1.0", {"only_common": True}, True),  # its twin is not common
        ("LGPL-2.1", {"only_common": True}, False),  # its twin has no row
        ("GPL-2.0-with-GCC-exception", {"only_common": True}, False),  # its is
        ("GPL-2.0-with-GCC-exception", {"exclude": ["GPL-2.0-only"]}, False),
    ],
)
def test_the_filters_of_a_name(
    detector: LicenseDetector, license_id: str, options: DetectOptions, dropped: bool
) -> None:
    assert name_filter(detector.db, options)(license_id) is dropped
