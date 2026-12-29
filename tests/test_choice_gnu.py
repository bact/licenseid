# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""A choice that names a GNU licence by its acronym and a version, no GNU
text held ("Dual licensed under the MIT or GPL Version 2 licenses", jQuery's
plugins and JSZip; roadmap item 91)."""
# pylint: disable=missing-function-docstring

import pytest
from conftest import GivenWarnings
from template_texts import long_text, template_texts_db

from licenseid.choicenames import gnu_stems
from licenseid.detector import LicenseDetector

GNU = ("GPL-2.0", "GPL-3.0", "LGPL-2.1")
IDS = ("ISC", "MIT", *(f"{gnu}-{form}" for gnu in GNU for form in ("only", "or-later")))


@pytest.fixture(name="detector", scope="module")
def _detector(tmp_path_factory: pytest.TempPathFactory) -> LicenseDetector:
    return LicenseDetector(str(template_texts_db(tmp_path_factory.mktemp("g"), IDS)))


def _answer(detector: LicenseDetector, text: str) -> list[str]:
    return [r["expression"] for r in detector.detect(text=text)][:1]


@pytest.mark.parametrize(
    ("names", "expected"),
    [
        ("the MIT or GPL Version 2 licenses", "GPL-2.0-only OR MIT"),
        ("the MIT license or GPLv3", "GPL-3.0-only OR MIT"),
        ("MIT and GPL v2", "GPL-2.0-only OR MIT"),
        ("GPLv2 or later and MIT", "GPL-2.0-or-later OR MIT"),
        ("the LGPL-2.1+ or MIT licenses", "LGPL-2.1-or-later OR MIT"),
        ("the LGPLv2.1 (or later) or MIT licenses", "LGPL-2.1-or-later OR MIT"),
    ],
)
@pytest.mark.parametrize("held", ["", long_text("MIT")], ids=["named", "text"])
def test_an_acronym_with_a_version_is_a_party(
    detector: LicenseDetector,
    given: GivenWarnings,
    names: str,
    expected: str,
    held: str,
) -> None:
    text = f"This project is dual licensed under {names}.\n\n{held}"
    assert _answer(detector, text) == [expected]
    guessed = "-only" in expected
    assert ("variant not stated" in given.conditions()) is guessed


def test_a_version_alone_is_a_guess_of_the_form(
    detector: LicenseDetector, given: GivenWarnings
) -> None:
    text = "This project is dual licensed under the MIT and GPLv2 licenses."
    (result,) = detector.detect(text=text, variant="or-later")
    assert result["expression"] == "GPL-2.0-or-later OR MIT"
    detector.detect(text=text)
    assert "variant not stated" in given.conditions()


@pytest.mark.parametrize(
    "names",
    [
        "the MIT and GPL licenses",  # no version
        "the MIT, GPLv2 and GPLv3 licenses",  # two GNU licences
        "the MIT or GPL version 2 or 3 licenses",
        "the MIT or GPLv4 licenses",  # none of the List
        "the MIT or LGPLv2 licenses",  # 2.0 or 2.1
        "the MIT or GPLv2 licenses, except the icons",
        "GPLv2 with the Classpath exception or MIT",
        "GPLv2 or a commercial license",
    ],
)
@pytest.mark.parametrize("held", ["", long_text("MIT")], ids=["named", "text"])
def test_a_doubtful_acronym_gives_none(
    detector: LicenseDetector, names: str, held: str
) -> None:
    text = f"This project is dual licensed under {names}.\n\n{held}"
    assert not _answer(detector, text)


@pytest.mark.parametrize(
    ("offer", "stems"),
    [
        ("GPLv2 or GPL-2.0", ["GPL-2.0"]),
        ("GPLv2 or LGPL 2.0", ["GPL-2.0", "LGPL-2.0"]),
        ("LGPLv2", []),  # 2.0 or 2.1
        ("LGPLv2 or MIT", []),
        ("LGPLv2+", ["LGPL-2.0"]),
        ("LGPL version 2 (or any later version)", ["LGPL-2.0"]),
        ("LGPL version 2, or (at your option) any later version", ["LGPL-2.0"]),
        ("AGPL version 3", ["AGPL-3.0"]),
        ("AGPLv1, LGPLv3 or GPLv1", ["AGPL-1.0", "LGPL-3.0", "GPL-1.0"]),
        ("LGPL 2.1.0", ["LGPL-2.1"]),
        ("GPL 2.1", []),
        ("AGPLv2", []),
        ("the GPL", []),
    ],
)
def test_the_gnu_licences_an_offer_names(offer: str, stems: list[str]) -> None:
    assert gnu_stems(offer) == stems
