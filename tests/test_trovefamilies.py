# SPDX-FileContributor: Arthit Suriyawongkul
# SPDX-FileCopyrightText: 2026-present Arthit Suriyawongkul
# SPDX-FileType: SOURCE
# SPDX-License-Identifier: Apache-2.0

"""Licence families (``licenseid.trovefamilies``)."""
# pylint: disable=missing-function-docstring

import json
from pathlib import Path

import pytest

from licenseid import family_of, in_family
from licenseid.familyrows import FAMILIES
from licenseid.plusoperator import grant_stem
from licenseid.trovefamilies import members
from licenseid.trovenames import TROVE_NAMES

_LIST = Path(__file__).parent / "fixtures" / "license-list" / "spdx-license-ids.json"
GPL = "GNU General Public License (GPL)"
GPL3 = "GNU General Public License v3 (GPLv3)"
GPL3_PLUS = "GNU General Public License v3 or later (GPLv3+)"
GPL2_PLUS = "GNU General Public License v2 or later (GPLv2+)"
GPL2 = "GNU General Public License v2 (GPLv2)"
LGPL2 = "GNU Lesser General Public License v2 (LGPLv2)"
LGPL2_PLUS = "GNU Lesser General Public License v2 or later (LGPLv2+)"
LGPL = "GNU Library or Lesser General Public License (LGPL)"
CC0 = "CC0 1.0 Universal (CC0 1.0) Public Domain Dedication"
CC = "Creative Commons"
PSF = "Python Software Foundation License"
OFL = "SIL Open Font License 1.1 (OFL-1.1)"
ALL_FAMILIES = TROVE_NAMES.keys() | FAMILIES.keys()


def _list_stems() -> set[str]:
    rows = json.loads(_LIST.read_text(encoding="utf-8"))["licenses"]
    return {grant_stem(row[0]) for row in rows}


@pytest.mark.parametrize(
    ("licence", "families"),
    [
        ("BSD-3-Clause", ("BSD License",)),
        ("bsd-3-clause", ("BSD License",)),
        ("Apache-2.0", ("Apache Software License",)),
        ("PSF-2.0", (PSF,)),
        ("Python-2.0", (PSF,)),
        ("Python-2.0.1", (PSF,)),
        ("CNRI-Python", ("Python License (CNRI Python License)",)),
        ("QPL-1.0-INRIA-2004", ("Qt Public License (QPL)",)),
        ("CC-BY-4.0", (CC,)),
        ("CC-PDM-1.0", (CC,)),
        ("CC0-1.0", (CC, CC0)),
        ("MIT", ("MIT License",)),
        ("MIT-0", ("MIT No Attribution License (MIT-0)",)),
        ("0BSD", ("BSD License", "Zero-Clause BSD (0BSD)")),
        ("BSD-3-Clause-HP", ("BSD License",)),
        ("BSD-Systemics-W3Works", ("BSD License",)),
        ("GPL-3.0-only", (GPL, GPL3)),
        ("gpl-3.0-ONLY", (GPL, GPL3)),
        ("GPL-3.0-or-later", (GPL, GPL2_PLUS, GPL3, GPL3_PLUS)),
        ("GPL-3.0+", (GPL, GPL2_PLUS, GPL3, GPL3_PLUS)),
        ("GPL-2.0", (GPL, GPL2)),
        ("LGPL-2.1+", (LGPL, LGPL2, LGPL2_PLUS)),
        ("LGPL-2.1-only", (LGPL, LGPL2)),
        ("GFDL-1.3", ("GNU Free Documentation License (FDL)",)),
        ("GFDL-1.3-INVARIANTS-ONLY", ("GNU Free Documentation License (FDL)",)),
        ("LicenseRef-X+", ()),
        ("MIT" * 10_000, ()),
        (" GPL-1.0 ", (GPL,)),
        ("GFDL-1.3-no-invariants-only", ("GNU Free Documentation License (FDL)",)),
        ("EFL-2.0", ("Eiffel Forum License", "Eiffel Forum License (EFL)")),
        ("UPL-1.0", ("Universal Permissive License (UPL)",)),
        ("GPL-2.0-with-GCC-exception", (GPL, GPL2)),
        ("gpl-3.0-WITH-gcc-exception", (GPL, GPL3)),
        ("GPL-3.0-with-GCC-exception+", ()),
        ("BSD-Protection", ("BSD License",)),
        ("BSD-Source-alt-GPL", ("BSD License",)),
        ("ClArtistic", ()),
        ("AMPAS", ()),
        ("FreeBSD-DOC", ()),
        ("LGPLLR", ()),
        ("Libpng", ()),
        ("libpng-2.0", ()),
        ("LicenseRef-Mine", ()),
        ("NoSuchID", ()),
        ("MIT+", ("MIT License",)),
        ("MIT-only", ()),
        ("Apache-2.0-or-later", ()),
        ("GPL-3.0-only+", ()),
        ("GFDL-1.3-invariants", ()),
        ("GFDL-1.3-invariants-or-later", ("GNU Free Documentation License (FDL)",)),
        (
            "AGPL-3.0-only",
            ("GNU Affero General Public License v3",),
        ),
        ("MIT++", ()),
        ("(MIT)", None),
        ("DocumentRef-a:LicenseRef-b", None),
        ("MIT/Apache-2.0", None),
        ("MIT\n", ("MIT License",)),
        ("MIT\nZlib", None),
        ("MIT OR Apache-2.0", None),
        ("GPL-2.0-only WITH Classpath-exception-2.0", (GPL, GPL2)),
        (
            "GPL-3.0-or-later\tWITH  GCC-exception-3.1",
            (GPL, GPL2_PLUS, GPL3, GPL3_PLUS),
        ),
        ("Apache-2.0 WITH LLVM-exception", ("Apache Software License",)),
        ("MIT WITH DocumentRef-a:AdditionRef-b", ("MIT License",)),
        ("LicenseRef-a WITH AdditionRef-b", ()),
        ("GPL-2.0-only with Classpath-exception-2.0", None),
        ("GPL-2.0-only WITH", None),
        ("GPL-2.0-only WITH a WITH b", None),
        ("GPL-2.0-only WITH a+", None),
        ("MIT WITH -", None),
        ("MIT WITH 1", ("MIT License",)),
        ("GPL-2.0-or-later WITH 389-exception", (GPL, GPL2_PLUS, GPL2)),
        ("MIT WITH AND", None),
        ("MIT WITH OR", None),
        ("MIT WITH WITH", None),
        ("MIT WITH ANDx", ("MIT License",)),
        ("GPL-2.0-with-GCC-exception WITH GCC-exception-2.0", None),
        ("MIT\u00a0WITH\u2003Classpath-exception-2.0", ("MIT License",)),
        ("MIT WITH\x1cx", None),
        ("MIT WITH LicenseRef-x", None),
        ("MIT WITH DocumentRef-a:b", None),
        ("MIT WITH AdditionRef-x", ("MIT License",)),
        ("MIT WITH additionref-x", ("MIT License",)),
        ("MIT WITH documentref-a:ADDITIONREF-x", ("MIT License",)),
        ("MIT WITH licenseref-x", None),
        ("MIT WITH DOCUMENTREF-a", None),
        ("GPL-2.0-only\nWITH a", None),
        ("(GPL-2.0-only WITH a)", None),
        ("MIT\tAND\tZlib", None),
        ("", None),
        ("  ", None),
    ],
)
def test_family_of(licence: str, families: tuple[str, ...] | None) -> None:
    assert family_of(licence) == families


@pytest.mark.parametrize(
    ("licence", "family", "answer"),
    [
        ("BSD-3-Clause", "BSD License", True),
        ("BSD-3-Clause", "License :: OSI Approved :: BSD License", True),
        ("Apache-2.0", "Apache Software License", True),
        ("MIT", "Apache Software License", False),
        ("MIT-0", "MIT License", False),
        ("GPL-3.0-only", GPL, True),
        ("GPL-3.0-only", GPL3, True),
        ("GPL-2.0-only", GPL3, False),
        ("GPL-2.0-only", GPL2_PLUS, None),
        ("GPL-3.0-only", GPL2_PLUS, None),
        ("GPL-1.0-only", GPL2_PLUS, False),
        ("GPL-3.0-or-later", GPL2_PLUS, True),
        ("LGPL-2.1-or-later", LGPL2_PLUS, True),
        ("LGPL-2.1-only", LGPL2, True),
        ("BSD-3-Clause", " BSD License\t", True),
        ("GPL-2.0-or-later", GPL2, True),
        ("GPL-2.0+", GPL2, True),
        ("GPL-1.0+", GPL2_PLUS, False),
        ("GPL-2.0", GPL2_PLUS, None),
        ("LGPL-2.1", LGPL2_PLUS, None),
        ("GPL-3.0-with-GCC-exception", GPL3_PLUS, None),
        ("GPL-3.0 WITH GCC-exception-3.1", GPL3_PLUS, None),
        ("GPL-3.0+ WITH GCC-exception-3.1", GPL3_PLUS, True),
        ("LGPL-3.0-only", LGPL2_PLUS, None),
        ("AGPL-3.0+", "GNU Affero General Public License v3 or later (AGPLv3+)", True),
        ("AGPL-3.0-only", "GNU Affero General Public License v3 or later (AGPLv3+)",
         None),
        ("CC0-1.0", f"License :: {CC0}", True),
        ("CC0-1.0", CC, True),
        ("MIT", CC, False),
        ("CC-BY-4.0", f"License :: {CC}", None),
        ("0BSD", "BSD License", True),
        ("Python-2.0", PSF, True),
        ("GPL-2.0-only WITH Classpath-exception-2.0", GPL, True),
        ("GPL-2.0-only WITH Classpath-exception-2.0", GPL2_PLUS, None),
        ("MIT", "OSI Approved", None),
        ("MIT", "Public Domain", None),
        ("MIT", "No Such License", None),
        ("MIT", "License :: BSD License", None),
        ("MIT OR BSD-3-Clause", "BSD License", None),
        ("MIT-only", "MIT License", False),
        # A licence with a notice added: its licence's family judges nothing.
        ("MPL-2.0-no-copyleft-exception", "Mozilla Public License 2.0 (MPL 2.0)",
         None),
        ("OFL-1.1-RFN", f"License :: OSI Approved :: {OFL}", None),
        ("ofl-1.1-no-rfn+", OFL, None),
        ("OFL-1.1-RFN", "MIT License", False),
        ("(BSD-3-Clause)", "BSD License", None),
    ],
)  # fmt: skip
def test_in_family(licence: str, family: str, answer: bool | None) -> None:
    assert in_family(licence, family) is answer


def test_a_classifier_read_as_a_licence_holds_it() -> None:
    for name, row in FAMILIES.items():
        entry = TROVE_NAMES.get(name)
        stems = {grant_stem(spdx_id) for spdx_id in entry.ids} if entry else set()
        assert stems <= set(row.members), name


def test_every_member_is_the_stem_of_a_list_id() -> None:
    stems = _list_stems()
    missing = {m for name in ALL_FAMILIES for m in members(name)} - stems
    assert not missing


def test_members_of_no_classifier() -> None:
    assert members("No Such License") == ()
    assert members("OSI Approved") == ()
    assert members("GNU General Public License v3 or later (GPLv3+)") == ("GPL-3.0",)


@pytest.mark.parametrize("form", ["", "-only", "-or-later", "+"])
def test_in_family_agrees_with_family_of(form: str) -> None:
    for member in {m for name in ALL_FAMILIES for m in members(name)}:
        families = family_of(member + form)
        assert families is not None
        for name in ALL_FAMILIES:
            answer = in_family(member + form, name)
            if name in families:
                assert answer is True, (member + form, name)
            elif answer is None:
                assert not members(name) or (
                    form in ("", "-only")
                    and "or later" in name
                    and member in members(name)
                ), (member + form, name)
            else:
                assert answer is False, (member + form, name)


@pytest.mark.parametrize(
    ("package", "detected", "classifier"),
    [
        ("html5rdf", "MIT", "MIT License"),
        ("isodate", "BSD-3-Clause", "BSD License"),
        ("pyshacl", "Apache-2.0", "Apache Software License"),
        ("fickling", "LGPL-3.0-or-later",
         "GNU Lesser General Public License v3 or later (LGPLv3+)"),
        ("jinja2", "BSD-3-Clause", "BSD License"),
        ("colorama", "BSD-3-Clause", "BSD License"),
        ("safetensors", "Apache-2.0", "Apache Software License"),
        ("trove-classifiers", "Apache-2.0", "Apache Software License"),
        ("ghp-import", "Apache-2.0", "Apache Software License"),
        ("mpmath", "BSD-3-Clause", "BSD License"),
        ("nodeenv", "BSD-3-Clause", "BSD License"),
        ("semantic-version", "BSD-2-Clause", "BSD License"),
        ("defusedxml", "PSF-2.0", PSF),
        ("mccabe", "MIT", "MIT License"),
    ],
)  # fmt: skip
def test_pitloom_packages(package: str, detected: str, classifier: str) -> None:
    """The packages of Pitloom's brief (2026-11-28): each detected licence is
    in the family its classifier names."""
    assert in_family(detected, f"License :: OSI Approved :: {classifier}"), package
